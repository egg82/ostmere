"""What the player owes in hours each time somebody is freshly hurt on one of a rate's `cards` (488). The first in the game waits for the
question about it, and any later one is owed as it happens."""
from collections.abc import Mapping
from dataclasses import replace

from ...design.cards import Card
from ...design.catalogue import Catalogue
from ...design.conditions import Fact
from ...design.effects import Effect, Event
from ...design.ids import EffectId, StateId
from ...engine.core.ids import CardId
from ..cardlife.odds import roll
from ..state import CardState, Economy, Finished
from ..stores import Town, acts
from .claims import owe
from .hours import takes_each

ASKED: Mapping[str, StateId] = {"game:hurt": StateId("o_fresh")}
"""By what a rate is `for`, the state that its question sets, answered or left. The sheets have no field for it."""
WAITS, SETTLED = 0, 1
"""What Economy.spent says of such a rate: the first hurt waits for its answer, or has had it. Not there: nobody has been hurt yet."""


def owed_by_hurt(catalogue: Catalogue) -> Mapping[CardId, tuple[Effect, ...]]:
    """Hours owed for a hurt, by the card it happens on."""
    return {card: tuple(e for e in rates if takes_each(e) and _asked(e)) for card, rates in catalogue.by_hurt.items()}


def rolled(economy: Economy, card: Card, state: CardState, finished: Finished, seed: int) -> tuple[Economy, Finished]:
    """What comes of a card that is done, and whether that hurt somebody."""
    outcome = roll(seed, card.id, state.turns, state.chances)
    harmed = any(o.harms for o in card.outcomes if o.id == outcome)
    return replace(economy, cards={**economy.cards, card.id: replace(state, harmed=harmed)}), replace(finished, outcome=outcome)


def hurt_on(town: Town, card: CardId) -> Economy:
    """Somebody has just been hurt on it, and its marks are put."""
    for effect in owed_by_hurt(town.plan.catalogue).get(card, ()):
        if effect.id not in town.economy.spent:
            town = _spent(town, effect.id, WAITS)
        elif acts(town, effect):
            town = _owed(town, effect)
    return town.economy


def answered(town: Town) -> Economy:
    """The first hurt's question has been answered or left. What is set later is for later hurts."""
    for effect in {e.id: e for rates in owed_by_hurt(town.plan.catalogue).values() for e in rates}.values():
        asked = _asked(effect)
        if town.economy.spent.get(effect.id) == WAITS and asked and town.facts.value((Fact.STATE, asked)) is not None:
            town = _spent(_owed(town, effect) if acts(town, effect) else town, effect.id, SETTLED)
    return town.economy


def _asked(effect: Effect) -> StateId | None:
    return next((ASKED[t.name] for t in effect.each if isinstance(t, Event) and t.name in ASKED), None)


def _owed(town: Town, effect: Effect) -> Town:
    return replace(town, economy=owe(town, replace(effect, each=())))


def _spent(town: Town, effect: EffectId, n: int) -> Town:
    return replace(town, economy=replace(town.economy, spent={**town.economy.spent, effect: n}))
