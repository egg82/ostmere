"""What comes if nobody looks in (EN54): the save moved forward by the game's own steps, and what is seen on the way."""
from collections.abc import Sequence
from dataclasses import replace
from fractions import Fraction

from ...design.catalogue import Catalogue
from ...design.conditions import Facts
from ...design.ids import StateId
from ...economy import steps
from ...economy.cards import state_of
from ...economy.limits.floors import spare
from ...economy.loop import Instant
from ...economy.stages import goes
from ...economy.state import Economy
from ...economy.steps import Forecast, Landing, Step, Stop
from ...economy.stores import amount_in
from ...engine.core.ids import CardId, StoreId
from ..actions import Action, GiveAnswer, Refusal, SceneShown, Why
from ..doing import do
from ..going import go, here
from ..known import Seam
from ..save import Save
from .desk import desk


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
