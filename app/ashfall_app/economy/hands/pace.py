"""How much of an hour's work somebody does in an hour: the player's own pace, and what is on a person's day. A tap
keeps the pace it began at to its end, and a mix goes by the needs that are felt now (main's design/core/core.txt: "A tap on HANDS runs
at the speed it had at its start")."""
from collections.abc import Mapping, Set
from dataclasses import replace
from fractions import Fraction

from ...design.cards import Bent, ByCrew, ByParty, Card
from ...design.conditions import Fact
from ...design.catalogue import Catalogue
from ...design.effects import CardTarget, CrewTarget, Do, Effect, Flow, Measured, On, PersonTarget, SkillTarget, StateTarget, StoreTarget
from ...design.evaluate import first
from ...design.ids import PLAYER, CrewId, EffectId, PersonId, PlaceId
from ...design.until_change.same import Same
from ...engine.core.ids import CardId, SkillId
from ..cardlife.hurts import in_bed, off_work
from ..limits.kinds import paced_cards
from ..needs.felt import pace, slowing
from ..needs.town import at_pace, slower
from ..placing import scribes, turns
from ..placing.on_crew import Crews
from ..settling.by_facts import people_in
from ..settling.once import by_facts, once
from ..state import Day, Economy
from ..shares import NONE, WHOLE
from ..stores import Town, acts, stands
from .hours import A_DAY, gives_back
from .mixes import runs


SLOWER, FASTER = Fraction(3, 4), Fraction(5, 4)
"""Of the usual pace, on a card of a skill that somebody is `slow` or `good` at (format.md, `abilities.jsonl`)."""


BEDS = {Measured("game:loft_sleepers"): EffectId("ii-4/r_loft_beds")}
"""The people that a rate counts and nobody names, by the rate that says how many there are."""
OWN_AT_HOME = "own_hand_cards_at_home"
"""The scope of a rate on the player's own hands, on the jobs at home and on no others."""
NOT_HOME = frozenset({PlaceId("watch"), PlaceId("house")})
"""Where the player stays when their state says that they are on the road. The jobs there go on."""
_BY_STATE, _AT_HOME = Same[tuple[Effect, ...]](), Same[tuple[Effect, ...]]()
_STOPPED = Same[dict[object, frozenset[CardId]]]()


def shifts(effect: Effect) -> bool:
    """So much more or less of an hour's work: of everybody's, of so many of the town's hands, of a person's, or of a crew's people's."""
    if effect.on is not On.SPEED or effect.op not in (Do.ADD, Do.TAKE) or effect.unit not in ("percent", "fraction"):
        return False
    named = any(isinstance(t, PersonTarget | CrewTarget) for t in (*effect.reaches, *effect.within))
    return Flow.TOWN in effect.reaches or any(t in BEDS for t in effect.within) or named


def _part(effect: Effect) -> Fraction:
    assert isinstance(effect.amount, Fraction)
    by = effect.amount / 100 if effect.unit == "percent" else effect.amount
    return -by if effect.op is Do.TAKE else by


@once
def of_all(town: Town) -> Fraction:
    """What the rates on the whole town's hands add to an hour of anybody's. A counted part of the town is nobody by name, so its
    rate is shared out over all of them."""
    made, more = town.plan.catalogue, NONE
    for effect in made.speeds:
        counted = next((BEDS[t] for t in effect.within if t in BEDS), None)
        if shifts(effect) and (counted or Flow.TOWN in effect.reaches) and acts(town, effect):
            share = WHOLE
            if counted:
                number, hands = made.effects[counted].amount, len(people_in(made, town.facts, town.economy.hurts))
                assert isinstance(number, Fraction)
                share = min(WHOLE, number / hands)
            more += _part(effect) * share
    return more


def _for_crew(town: Town, effect: Effect, crew: CrewId) -> bool:
    """One after a card that the crews take a stage each holds from the end of the crew's own stage: its `when` allows for the days from
    the first turn to the last, so a crew's days count on from its own as the last one's do. Any other holds while its `when` does."""
    made = town.plan.catalogue
    card = next((made.cards[t.card] for t in effect.reaches if isinstance(t, CardTarget)), None)
    if card is None:
        return acts(town, effect)
    assert isinstance(card.doer, ByCrew) and isinstance(by := card.doer.crew, StateTarget)
    if card.id not in town.economy.cards or crew not in (gone := turns.had(town, card)):
        return False
    ended = gone[crew]
    since = town.facts.value((Fact.DAYS, card.id)) if ended is None else (town.economy.time - ended) // turns.DAY
    if isinstance(since, int) and since < 0:
        return False
    then = town if not isinstance(since, int) else replace(town, facts=town.facts.supposing({(Fact.DAYS, card.id): since + len(made.states[by.state].values)}))
    return stands(then, effect)


def _people(crews: Crews, crew: CrewId) -> tuple[PersonId, ...]:
    """Those of a crew, out on a job or not, but for any who have left it."""
    record = crews.records.get(crew)
    return () if record is None else tuple(who for who in crews.members(record, crews.here) if not crews.left(crew, who))


@once
def of_theirs(town: Town) -> Mapping[PersonId, Fraction]:
    """What the rates on a person, or on a crew's people, add to an hour of each one's, whatever they work on. Somebody in two of a
    rate's crews gets it once."""
    crews, out = Crews(town), dict[PersonId, Fraction]()
    for effect in town.plan.catalogue.speeds:
        if not shifts(effect):
            continue
        people = set[PersonId]()
        for target in (*effect.reaches, *effect.within):
            if isinstance(target, CrewTarget) and _for_crew(town, effect, target.crew):
                people.update(_people(crews, target.crew))
            elif isinstance(target, PersonTarget) and acts(town, effect):
                people.add(target.person)
        for who in people:
            out[who] = out.get(who, NONE) + _part(effect)
    return out


def by_state(catalogue: Catalogue) -> tuple[Effect, ...]:
    """The rates on all the work of the one person whom a state names."""
    return _BY_STATE.of(catalogue, lambda: tuple(
        e for e in catalogue.speeds if isinstance(e.amount, Fraction) and not e.each and not e.meant and not paced_cards(e)
        and e.reaches and all(isinstance(t, StateTarget) for t in e.reaches) and (e.op is Do.TIMES or gives_back(e))))


@once
def of_the_named(town: Town) -> Mapping[object, Fraction]:
    """So many times the pace of an hour of each person whom a state names, by the rates on them and what has come back since."""
    times, back = dict[object, Fraction](), dict[object, Fraction]()
    for effect in by_state(town.plan.catalogue):
        assert isinstance(effect.amount, Fraction)
        given = gives_back(effect)
        if effect.id in town.economy.spent if given else acts(town, effect):
            for who in _named(town, effect):
                if given:
                    back[who] = back.get(who, NONE) + effect.amount
                else:
                    times[who] = times.get(who, WHOLE) * effect.amount
    return {who: by + (WHOLE - by) * back.get(who, NONE) for who, by in times.items()}


def stopped_at_home(town: Town) -> frozenset[CardId]:
    """The jobs at home that the player's own hands do nothing on, while a rate says so. Whoever else is on one goes on, and so does the
    player's rest: it meets a need, and that isn't work."""
    made = town.plan.catalogue
    rates = _AT_HOME.of(made, lambda: tuple(e for e in made.speeds if e.scope == OWN_AT_HOME and e.op is Do.TIMES and e.amount == 0))
    return by_facts(town, _STOPPED, OWN_AT_HOME, lambda: frozenset(
        card.id for card in made.cards.values() if card.place not in NOT_HOME and not (card.standing and card.standing.meets) and (card.at_share or not isinstance(card.doer, ByParty))
    ) if any(acts(town, rate) for rate in rates) else frozenset())


def kept_off(town: Town, who: PersonId) -> Set[CardId]:
    """The cards that their hands can't be on now: for a hurt, or because the player is away from home."""
    off = off_work(town, who)
    return off | stopped_at_home(town) if who == PLAYER else off


def abilities(town: Town, who: PersonId) -> Bent | None:
    """Their row that holds now."""
    return first(town.plan.catalogue.abilities.get(who, ()), town.facts.holds)


def cannot(town: Town, who: PersonId, card: Card) -> bool:
    of = abilities(town, who)
    return of is not None and first(card.skill, town.facts.holds) in of.cant


@once
def of_a_skill(town: Town) -> Mapping[tuple[PersonId, SkillId], Fraction]:
    """So many times the pace of an hour of one person, on the jobs of a skill: the rates on a skill that have that person for their scope."""
    out = dict[tuple[PersonId, SkillId], Fraction]()
    for effect in town.plan.catalogue.speeds:
        if effect.op is Do.TIMES and isinstance(effect.amount, Fraction) and not effect.each and not effect.meant and not paced_cards(effect) and acts(town, effect):
            for who in (t.person for t in effect.within if isinstance(t, PersonTarget)):
                for skill in (t.skill for t in effect.reaches if isinstance(t, SkillTarget)):
                    out[who, skill] = out.get((who, skill), WHOLE) * effect.amount
    return out


_PACES = Same[dict[object, Fraction]]()


def skill_pace(town: Town, who: PersonId, card: Card) -> Fraction:
    """What an hour of theirs on the card is worth beside the usual, by its skill: by the rates on that skill of theirs, but on a
    lesson, and by their ability at it. A rate that names them on the job stands in place of the ability."""
    return by_facts(town, _PACES, (who, card.id), lambda: _skill_pace(town, who, card))


def _skill_pace(town: Town, who: PersonId, card: Card) -> Fraction:
    of, theirs = abilities(town, who), of_a_skill(town)
    skill = first(card.skill, town.facts.holds) if of or theirs else None
    if skill is None:
        return WHOLE
    rated = WHOLE if card.lesson else theirs.get((who, skill), WHOLE)
    if of is None or skill not in of.slow and skill not in of.good:
        return rated
    job = {CardTarget(card.id), SkillTarget(skill), *(StoreTarget(store) for store, _ in (card.standing.makes if card.standing else ()))}
    named = (town.plan.catalogue.effects[rate] for rate in of.named)
    if any(job.intersection((*rate.reaches, *rate.within)) and acts(town, rate) for rate in named):
        return rated
    return rated * (SLOWER if skill in of.slow else FASTER)


def player_pace(town: Town) -> Fraction:
    needs, day = town.plan.catalogue.needs, town.economy.days.get(PLAYER, Day(None))
    slowed = day.slowed
    kept = slowed is not None and runs(town, PLAYER).card == slowed[0]
    by = at_pace(Fraction(day.slower, 1000) if kept else slower(town))
    return by * pace(needs, town.facts, slowed[1] if slowed and kept else slowing(needs, town.facts))


def paced(town: Town) -> Economy:
    """What slows a tap is fixed as it begins, and forgotten as the hands leave it."""
    day = town.economy.days.get(PLAYER, Day(None))
    if day.tap == (day.slowed[0] if day.slowed else None):
        return town.economy
    slowed = None if day.tap is None else (day.tap, slowing(town.plan.catalogue.needs, town.facts))
    return replace(town.economy, days={**town.economy.days, PLAYER: replace(day, slowed=slowed, slower=0 if slowed is None else int(slower(town) * 1000))})


def fit(town: Town, who: PersonId) -> Fraction:
    """The hand-hours an hour somebody is good for. Item S5 lowers it for the sick."""
    if who in in_bed(town) or who in turns.resting(town):
        return NONE
    pace_now = player_pace(town) if who == PLAYER else at_pace(slower(town))
    return pace_now * of_the_named(town).get(who, WHOLE) * of_their_days(town).get(who, WHOLE) * (WHOLE + of_all(town)) * (WHOLE + of_theirs(town).get(who, NONE))


@once
def whole_scribes(town: Town) -> tuple[PersonId, ...]:
    return scribes.whole(town, _own_days(town), frozenset(in_bed(town)))


@once
def of_their_days(town: Town) -> Mapping[object, Fraction]:
    """Each day beside everybody's, with what a clerk beside them does."""
    days = _own_days(town)
    return {**days, **{who: days.get(who, WHOLE) + n / A_DAY for who, n in zip(whole_scribes(town), scribes.clerks(town), strict=False)}}


@once
def _own_days(town: Town) -> Mapping[object, Fraction]:
    """Each day beside everybody's that a rate is on: the last that sets it, and what others add, times what multiplies that."""
    out = dict[object, tuple[Fraction, Fraction, Fraction]]()
    for effect in town.plan.day_changes:
        if not acts(town, effect):
            continue
        assert isinstance(effect.amount, Fraction)
        for who in set(_named(town, effect)):
            day, more, times = out.get(who, (Fraction(A_DAY), NONE, WHOLE))
            if effect.op is Do.SET:
                day = effect.amount
            elif effect.op is Do.TIMES:
                times *= effect.amount
            else:
                more += effect.amount
            out[who] = day, more, times
    return {who: max(NONE, day + more * times) / A_DAY for who, (day, more, times) in out.items()}


def _named(town: Town, effect: Effect) -> tuple[object, ...]:
    """Those its scope names, and with none there those it reaches."""
    scope = tuple(t.person for t in effect.within if isinstance(t, PersonTarget))
    return scope or tuple(t.person if isinstance(t, PersonTarget) else town.facts.value((Fact.STATE, t.state))
                          for t in effect.reaches if isinstance(t, PersonTarget | StateTarget))
