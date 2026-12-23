"""What comes if nobody looks in (EN54): the save moved forward by the game's own steps, and what is seen on the way."""
from collections.abc import Iterator, Sequence
from dataclasses import replace
from fractions import Fraction

from ...design.catalogue import Catalogue
from ...design.conditions import Facts
from ...design.ids import OPENING, PLAYER, StateId
from ...economy import steps
from ...economy.cards import asks, state_of
from ...economy.hands.mixes import shares_of
from ...economy.hands.until import units
from ...economy.limits.floors import floor, spare
from ...economy.loop import Instant, Loop
from ...economy.settling.spans import reaches
from ...economy.skills.learning import rising
from ...economy.skills.tops import reach
from ...economy.stages import goes
from ...economy.state import Day, Economy, SkillAt, StoreAt, StoreShare
from ...economy.steps import Forecast, Landing, Step, Stop
from ...economy.stores import NO_CAP, amount_in, cap
from ...engine.core.ids import CardId, StoreId
from ...engine.core.units import RATE_SCALE
from ..actions import Action, GiveAnswer, Refusal, SceneShown, Why
from ..doing import do
from ..going import go, here
from ..known import Seam
from ..save import Save
from ..screen import GoalView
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


def ahead(save: Save, catalogue: Catalogue, until: int, stop: Stop | None) -> Forecast:
    goals = tuple(card.id for card in desk(save, catalogue, Seam()).cards if goes(card))
    watch = _Watch(save.economy, goals)

    def run(economy: Economy, made: Catalogue, facts: Facts, to: int, seed: int, watched: frozenset[StateId] | None) -> Step:
        return steps.run(economy, made, facts, to, seed, watched, watch.see)

    gone = go(save, catalogue, until, replace(Seam(), run=run), stop)
    lands = dict[CardId, int]()
    for done in gone.finished:
        lands.setdefault(done.card, done.at)
    landings = tuple(Landing(card, lands.get(card, watch.home.get(card)), watch.short.get(card)) for card in goals)
    return Forecast(gone.save.economy.time, landings, watch.rates or {}, watch.fills, watch.empties, {})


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
    d = desk(save, catalogue, Seam())
    active = d.save.economy.days.get(PLAYER, Day(None)).active
    if any(catalogue.cards[card].stretch != OPENING for card in shares_of(d.at.town, active)):
        return ()   # the queue takes no such mix
    economy = replace(d.save.economy, orders=replace(d.save.economy.orders, queue=()), days={**d.save.economy.days, PLAYER: Day(active)})
    at = Loop(economy, catalogue, d.facts).now()
    return (*(goal for store in d.stores for goal in _of_store(d, at, store)), *_of_skills(d, at))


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
