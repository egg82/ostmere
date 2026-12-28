"""How much of an hour's work somebody does in an hour: the player's own pace, and what is on a person's day. A tap
keeps the pace it began at to its end, and a mix goes by the needs that are felt now (main's design/core/core.txt: "A tap on HANDS runs
at the speed it had at its start")."""
from dataclasses import replace
from fractions import Fraction

from ...design.cards import Bent, ByCrew, Card
from ...design.conditions import Fact
from ...design.effects import CardTarget, CrewTarget, Do, Effect, Flow, Measured, On, PersonTarget, SceneTarget, SkillTarget, StateTarget, StoreTarget
from ...design.evaluate import first
from ...design.ids import PLAYER, CrewId, EffectId, PersonId
from ..cardlife.hurts import in_bed
from ..needs.felt import pace, slowing
from ..needs.town import at_pace, slower
from ..placing import turns
from ..settling.by_facts import people_in
from ..settling.once import once
from ..state import Day, Economy
from ..shares import NONE, WHOLE
from ..stores import Town, acts, stands
from .hours import A_DAY
from .mixes import runs


SLOWER, FASTER = Fraction(3, 4), Fraction(5, 4)
"""Of the usual pace, on a card of a skill that somebody is `slow` or `good` at (format.md, `abilities.jsonl`)."""


BEDS = {Measured("game:loft_sleepers"): EffectId("ii-4/r_loft_beds")}
"""The people that a rate counts and nobody names, by the rate that says how many there are."""


def shifts(effect: Effect) -> bool:
    """So much more or less of an hour's work: of everybody's, of so many of the town's hands, or of crews on their own jobs, by turns after a
    card or all at once after a visit."""
    if effect.on is not On.SPEED or effect.op not in (Do.ADD, Do.TAKE) or effect.unit not in ("percent", "fraction"):
        return False
    of_crews = any(isinstance(t, CardTarget | SceneTarget) for t in effect.reaches) and any(isinstance(t, CrewTarget) for t in effect.within)
    return Flow.TOWN in effect.reaches or any(t in BEDS for t in effect.within) or of_crews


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


@once
def of_own(town: Town, crew: CrewId) -> Fraction:
    """What the rates on a crew add to an hour on its own jobs. One after a visit holds for all of them while its `when` does. One after a
    card that the crews take a stage each holds from the end of the crew's own stage: its `when` allows for the days from the first turn
    to the last, so a crew's days count on from its own as the last one's do."""
    made, more = town.plan.catalogue, NONE
    for effect in made.speeds:
        if not shifts(effect) or CrewTarget(crew) not in effect.within:
            continue
        if any(isinstance(t, SceneTarget) for t in effect.reaches):
            if acts(town, effect):
                more += _part(effect)
            continue
        card = next((made.cards[t.card] for t in effect.reaches if isinstance(t, CardTarget)), None)
        if card is None or not isinstance(card.doer, ByCrew) or not isinstance(by := card.doer.crew, StateTarget):
            continue
        if card.id not in town.economy.cards or crew not in (gone := turns.had(town, card)):
            continue
        ended = gone[crew]
        since = town.facts.value((Fact.DAYS, card.id)) if ended is None else (town.economy.time - ended) // turns.DAY
        if isinstance(since, int) and since < 0:
            continue
        then = town if not isinstance(since, int) else replace(town, facts=town.facts.supposing({(Fact.DAYS, card.id): since + len(made.states[by.state].values)}))
        if stands(then, effect):
            more += _part(effect)
    return more


def abilities(town: Town, who: PersonId) -> Bent | None:
    """Their row that holds now."""
    return first(town.plan.catalogue.abilities.get(who, ()), town.facts.holds)


def cannot(town: Town, who: PersonId, card: Card) -> bool:
    of = abilities(town, who)
    return of is not None and first(card.skill, town.facts.holds) in of.cant


def skill_pace(town: Town, who: PersonId, card: Card) -> Fraction:
    """What an hour of theirs on the card is worth beside the usual, by its skill. A rate that names them on the job stands in its place."""
    of = abilities(town, who)
    skill = first(card.skill, town.facts.holds) if of else None
    if of is None or skill is None or skill not in of.slow and skill not in of.good:
        return WHOLE
    job = {CardTarget(card.id), SkillTarget(skill), *(StoreTarget(store) for store, _ in (card.standing.makes if card.standing else ()))}
    named = (town.plan.catalogue.effects[rate] for rate in of.named)
    if any(job.intersection((*rate.reaches, *rate.within)) and acts(town, rate) for rate in named):
        return WHOLE
    return SLOWER if skill in of.slow else FASTER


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
    return pace_now * _to_have(town, who) * (WHOLE + of_all(town))


def _to_have(town: Town, who: PersonId) -> Fraction:
    """Their day beside everybody's, by the rates on it: the last that sets it, and what others add."""
    day, more = Fraction(A_DAY), NONE
    for effect in town.plan.day_changes:
        if acts(town, effect) and who in _named(town, effect):
            assert isinstance(effect.amount, Fraction)
            day, more = (effect.amount, more) if effect.op is Do.SET else (day, more + effect.amount)
    return max(NONE, day + more) / A_DAY


def _named(town: Town, effect: Effect) -> tuple[object, ...]:
    """Those its scope names, and with none there those it reaches."""
    scope = tuple(t.person for t in effect.within if isinstance(t, PersonTarget))
    return scope or tuple(t.person if isinstance(t, PersonTarget) else town.facts.value((Fact.STATE, t.state))
                          for t in effect.reaches if isinstance(t, PersonTarget | StateTarget))
