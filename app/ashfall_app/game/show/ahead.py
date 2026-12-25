"""What comes if nobody looks in (EN54): the save moved forward by the game's own steps, and what is seen on the way."""
import math
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import replace
from fractions import Fraction

from ...design.catalogue import Catalogue
from ...design.conditions import Fact, Facts, Name, Value
from ...design.facts import KeptFacts
from ...design.ids import OPENING, PLAYER, PersonId, StateId
from ...economy import steps
from ...economy.cards import Wait, asks, passes_in, paces, state_of, waits
from ...economy.hands.mixes import shares_of
from ...economy.hands.until import units
from ...economy.limits.floors import floor, spare
from ...economy.limits.levels import to_come
from ...economy.loop import Instant, Loop, Over
from ...economy.settling.spans import reaches
from ...economy.skills.learning import rising
from ...economy.skills.tops import reach
from ...economy.stages import by_level, goes
from ...economy.state import Day, Economy, SkillAt, StoreAt, StoreShare
from ...economy.steps import Forecast, Landing, Step, Stop
from ...economy.stores import NO_CAP, Town, amount_in, cap
from ...engine.core.ids import CardId, MixId, SkillId, StoreId
from ...engine.core.units import RATE_SCALE
from ..actions import Action, GiveAnswer, Refusal, SceneShown, Why
from ..doing import do
from ..going import go, here
from ..known import Seam
from ..save import Save
from ..told import ComingView
from ..work import GoalView, SkillAheadView
from .desk import Desk, desk


def tried(save: Save, catalogue: Catalogue, trying: Sequence[Action]) -> Save | Refusal:
    """A copy with the actions done. An answer or a scene can't be tried: it would tell what comes of it."""
    for action in trying:
        if isinstance(action, GiveAnswer | SceneShown):
            return Refusal(Why.NOT_OFFERED)
        given = do(save, catalogue, action, Seam())
        if isinstance(given, Refusal):
            return given
        save = here(given.save, catalogue, Seam())
    return save


def ahead(save: Save, catalogue: Catalogue, until: int, stop: Stop | None, paced: bool = False) -> Forecast:
    """`paced`: what the look didn't reach goes by the pace of what it saw (`_by_pace`)."""
    goals = tuple(card.id for card in desk(save, catalogue, Seam()).cards if goes(card))
    watch = _Watch(save.economy, goals)

    def run(economy: Economy, made: Catalogue, facts: Facts, to: int, seed: int, watched: frozenset[StateId] | None, over: Over | None) -> Step:
        return steps.run(economy, made, facts, to, seed, watched, watch.see, over)

    gone = go(save, catalogue, until, replace(Seam(), run=run), stop)
    lands = dict[CardId, int]()
    for done in gone.finished:
        lands.setdefault(done.card, done.at)
    landings = tuple(Landing(card, lands.get(card, watch.home.get(card)), watch.short.get(card)) for card in goals)
    found = Forecast(gone.save.economy.time, landings, watch.rates or {}, watch.fills, watch.empties, {})
    return _by_pace(save.economy, desk(gone.save, catalogue, Seam()).at, found) if paced and found.until > save.economy.time else found


def _by_pace(began: Economy, at: Instant, found: Forecast) -> Forecast:
    """SC40: what hasn't landed, filled or run out by `found.until`, where `at` stands, comes when what is left has moved at the pace it
    moved at since `began`. Such a time is later than `until`. Where nothing of it moved there is none."""
    now, span = at.town.economy, found.until - began.time

    def then(left: int, moved: int) -> int | None:
        return found.until + math.ceil(Fraction(left * span, moved)) if moved > 0 else None

    fills, empties = dict(found.fills), dict(found.empties)
    for store, room in at.caps.items():
        there = amount_in(now, store)
        moved = there - amount_in(began, store)
        if store in empties:
            continue
        if there and (out := then(there, -moved)) is not None:
            empties[store] = out
        elif store not in fills and there < room < NO_CAP and (full := then(room - there, moved)) is not None:
            fills[store] = full
    landings = tuple(x if x.at is not None else _lands(began, at, x, found.until, then) for x in found.landings)
    return replace(found, landings=landings, fills=fills, empties=empties)


def _lands(began: Economy, at: Instant, was: Landing, until: int, then: Callable[[int, int], int | None]) -> Landing:
    """A job under way goes by its time or by the work done on it. One that waits for stores alone goes by the last of them to come,
    and then its own time, where it passes by itself."""
    town, economy = at.town, at.town.economy
    card, state = town.plan.catalogue.cards[was.card], state_of(economy, was.card)
    if state.ends is not None and not state.held:
        return replace(was, at=state.ends) if state.ends > until else was
    if (pace := paces(town, at.table.hands).get(card.id)) is not None:
        earlier = state_of(began, card.id).work
        assert state.work is not None
        return replace(was, at=then(pace[1], state.work.start_value - (earlier.start_value if earlier else 0)))
    if card.id not in town.at_hand or waits(town, card) != (Wait.PILE,):
        return was
    comes = list[tuple[bool, int, StoreId]]()
    for (name, store), wanted in at.wants.items():
        if name == card.id and (left := wanted - spare(town, store)) > 0:
            held = state.pile.get(store, 0) - state_of(began, name).pile.get(store, 0)
            when = then(left, amount_in(economy, store) - amount_in(began, store) + held)
            comes.append((when is None, when or left, store))
    if not comes:
        return was
    never, when, store = max(comes)
    takes = passes_in(card, town.facts) if card.passes and not by_level(card) else 0
    return Landing(card.id, None if never else when + takes, store)


class _Watch:
    def __init__(self, begins: Economy, goals: tuple[CardId, ...]) -> None:
        self._stage = {card: self._at_stage(begins, card) for card in goals}
        self._full, self._out = dict[StoreId, bool](), dict[StoreId, bool]()
        self.rates: dict[StoreId, Fraction] | None = None
        self.fills, self.empties = dict[StoreId, int](), dict[StoreId, int]()
        self.short = dict[CardId, StoreId]()
        self.home = dict[CardId, int]()
        """When a card that finishes only at a visit is done but for that (EN51)."""

    @staticmethod
    def _at_stage(economy: Economy, card: CardId) -> tuple[int, int]:
        state = state_of(economy, card)
        return state.stage, state.turns

    def see(self, at: Instant) -> None:
        economy = at.town.economy
        for card in self._stage:
            if state_of(economy, card).held:
                self.home.setdefault(card, economy.time)
        if self.rates is None:
            self.rates = {store: rate for store, rate in at.table.rates.items() if rate}
        for store, cap in at.caps.items():
            there = amount_in(economy, store)
            for is_so, was, first in ((there >= cap, self._full, self.fills), (there == 0, self._out, self.empties)):
                if is_so and was.get(store) is False:
                    first.setdefault(store, economy.time)
                was[store] = is_so
        waits = dict[CardId, list[tuple[bool, Fraction, StoreId]]]()
        for (card, store), left in at.wants.items():
            if (more := left - spare(at.town, store)) > 0 and card in self._stage and self._at_stage(economy, card) == self._stage[card]:
                comes = at.table.rates.get(store, Fraction(0)) + at.table.piles.get((card, store), Fraction(0))
                waits.setdefault(card, []).append((comes <= 0, more / comes if comes > 0 else Fraction(more), store))
        self.short |= {card: max(stores)[2] for card, stores in waits.items()}


SHARES = (2_500, 5_000, 7_500, 10_000)
"""Those that today's page names. Basis points."""


def runs_to(save: Save, catalogue: Catalogue) -> tuple[GoalView, ...]:
    """What the player's own mix would run to: each goal that lands while nothing is over it, by the rates it begins with. A mix is
    queued with one of these to end it (SC22), since one that never lands would hold the queue for good.
    The soonest level of each store on screen that a card on screen asks for, the store's shares under it, then each skill's next level."""
    d, active, at = _by_mix(save, catalogue)
    if any(catalogue.cards[card].stretch != OPENING for card in shares_of(d.at.town, active)):
        return ()   # the queue takes no such mix
    return (*(goal for store in d.stores for goal in _of_store(d, at, store)), *_of_skills(d, at))


def skills_beside(stood: Save, tried: Save, catalogue: Catalogue) -> tuple[SkillAheadView, ...]:
    """Each skill that the player's mix raises in either save, with when its next level comes in each. By the same rates as
    `runs_to`, for a mix of any stretch."""
    now, then = (_skills_of(save, catalogue) for save in (stood, tried))
    return tuple(SkillAheadView(skill, name, level, now[skill][2] if skill in now else None, then[skill][2] if skill in then else None)
                 for skill, (name, level, _) in {**now, **then}.items())


def _skills_of(save: Save, catalogue: Catalogue) -> dict[SkillId, tuple[str, int, int]]:
    """Its name, the next level and when that comes."""
    d, _, at = _by_mix(save, catalogue)
    return {until.skill: (goal.name, until.level, goal.lands_at) for goal in _of_skills(d, at) if isinstance(until := goal.until, SkillAt)}


def _by_mix(save: Save, catalogue: Catalogue) -> tuple[Desk, MixId | None, Instant]:
    """The town with the player's mix and no rule or queue over it."""
    d = desk(save, catalogue, Seam())
    active = d.save.economy.days.get(PLAYER, Day(None)).active
    economy = replace(d.save.economy, orders=replace(d.save.economy.orders, queue=()), days={**d.save.economy.days, PLAYER: Day(active)})
    return d, active, Loop(economy, catalogue, d.facts).now()


def _of_store(d: Desk, at: Instant, store: StoreId) -> Iterator[GoalView]:
    town, there = at.town, amount_in(at.town.economy, store)
    room, name = cap(town, store), d.words.own.get(f"item:{store}", "")
    asked = [n - state_of(town.economy, card.id).pile.get(store, 0) + floor(town, store) for card in d.cards
             if (n := asks(town, card, None).get(store))]
    levels = [StoreAt(store, min(open_))] if (open_ := [n for n in asked if there < n <= room]) else []
    shares = [StoreShare(store, bp) for bp in SHARES] if room < NO_CAP else []
    for until in (*levels, *shares):
        lands = reaches(at.table.rates.get(store, Fraction(0)), town.economy.time, units(town, until) - there)
        if lands is not None:
            yield GoalView(until, name, lands)


def _of_skills(d: Desk, at: Instant) -> Iterator[GoalView]:
    town = at.town
    for skill, rate in rising(town, at.table.each)[1].items():
        learned, name = town.economy.skills.get(skill), d.words.own.get(f"skill:{skill}")
        opens = d.catalogue.opens.skills.get(skill)
        if learned is None or name is None or d.first_day and (opens is None or not d.facts.holds(opens)):
            continue
        stands = reach(learned, town.plan.catalogue.effects)
        if stands.next is None:
            continue
        left = stands.next - learned.work.start_value
        work = max(-(-left // 2), left - learned.ahead)   # what is ahead gives as much again
        lands = reaches(rate, town.economy.time, work * RATE_SCALE - learned.part)
        if lands is not None:
            yield GoalView(SkillAt(skill, stands.level + 1), name, lands)


FAR = 86_400
"""From here on today's page has the other wording."""


class _Then:
    """What a condition reads once the time or a level has moved on, and all else as it is now."""

    kept: Mapping[str, Value] = {}

    def __init__(self, now: Facts) -> None:
        self.now, self.moved = now, dict[Name, Value]()

    def value(self, name: Name) -> Value | frozenset[str]:
        return self.moved[name] if name in self.moved else self.now.value(name)

    def busy(self, person: PersonId) -> CardId | None:
        return self.now.busy(person)


def coming(d: Desk) -> ComingView | None:
    """The first second at which a scene of the opening that has something to say lands, by the clock and today's rates alone. Whatever
    waits for the player as well isn't known to come."""
    if not d.first_day:
        return None
    at_rest = _without_hands(d)
    facts, catalogue, now = at_rest.town.facts, d.catalogue, d.save.economy.time
    waits = [b for b in catalogue.lands_now if b.id not in d.save.story.seen and not facts.holds(b.when)
             and any(line.text for line in catalogue.lines.get(str(b.id), ()))]
    rules = {name: rule for name, rule in catalogue.rules.items() if (fixed := catalogue.states[StateId(name)].fixed) is None or not facts.holds(fixed)}
    source = _Then(facts)
    then = KeptFacts(rules, {b.id: b.when for b in catalogue.beats.values()}, source)
    turns = sorted([*_levels(at_rest), *_stages(at_rest.town)], key=lambda turn: turn[0])
    for at, told in turns:
        source.moved.update(told)
        then.changed(*told)
        if any(then.holds(b.when) and then.holds(b.hush) for b in waits):
            return ComingView(at, at - now >= FAR)
    return None


def _without_hands(d: Desk) -> Instant:
    """The town with the player at nothing: what a tap or the player's mix brings doesn't come by itself."""
    economy = d.save.economy
    if economy.days.get(PLAYER, Day(None)) == Day(None):
        return d.at
    return Loop(replace(economy, orders=replace(economy.orders, queue=()), days={**economy.days, PLAYER: Day(None)}), d.catalogue, d.facts).now()


def _levels(at_rest: Instant) -> Iterator[tuple[int, Mapping[Name, Value]]]:
    for state, (at, on) in to_come(at_rest.town, at_rest.table).items():
        yield at, {(Fact.STATE, state): on}


def _stages(town: Town) -> Iterator[tuple[int, Mapping[Name, Value]]]:
    """Of each card that passes by itself: the end of the stage under way, and of those after it that wait for nothing."""
    for name, state in town.economy.cards.items():
        card = town.plan.catalogue.cards[name]
        if state.ends is None or not card.passes or card.stages is None:
            continue
        lasts = 0 if by_level(card) or asks(town, card, None) else passes_in(card, town.facts)
        for more, stage in enumerate(range(state.stage + 1, card.stages + 1)):
            if more and (not lasts or stage in card.needs):
                break
            yield state.ends + more * lasts, {(Fact.STAGE, name): stage, (Fact.DONE, name): stage >= card.stages}
