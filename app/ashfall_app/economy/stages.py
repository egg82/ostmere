"""Where a card stands, from its record and its share of the save alone."""
from collections.abc import Mapping
from fractions import Fraction

from ..design.cards import Again, ByParty, Card
from ..design.conditions import ALWAYS, Facts
from ..design.evaluate import first
from ..engine.core.ids import StoreId
from .state import CardState

OWN_DAYS = StoreId("own_days")
"""An input that is no store: days of the player's whole share. The stage lasts that long (EN105)."""


def under_way(state: CardState) -> bool:
    return state.work is not None


def finished(state: CardState, card: Card) -> bool:
    return card.stages is not None and state.stage >= card.stages


def between(state: CardState, card: Card) -> bool:
    return not under_way(state) and not finished(state, card)


def goes_on(card: Card) -> bool:
    """It has no last time: a line of the mix, or a card that is done as often as there are hours for it."""
    return card.standing is not None or card.stages is None


def needs_met(state: CardState, card: Card, facts: Facts) -> bool:
    """What the next stage `needs` holds (EN37)."""
    return facts.holds(card.needs.get(state.stage + 1, ALWAYS))


def price(card: Card, facts: Facts) -> Mapping[StoreId, Fraction]:
    """What the next stage takes from the stores."""
    return {store: n for store, n in (first(card.inputs, facts.holds) or {}).items() if store != OWN_DAYS}


def own_days(card: Card, facts: Facts) -> Fraction:
    return (first(card.inputs, facts.holds) or {}).get(OWN_DAYS, Fraction(0))


def unlisted(card: Card) -> bool:
    """It passes by itself and waits for no tap, so there is nothing in it for the player to see or do."""
    return card.passes and card.again is not Again.TAP


def by_level(card: Card) -> bool:
    """It passes by itself, and teaches the player a skill whose level makes it faster, so its end isn't known as it starts."""
    return card.passes and any(case.value for case in card.skill)


def goes(card: Card) -> bool:
    """False for a card with no end that asks for nobody, no work and no price. It is only there to be read and set."""
    asks = any(case.value for case in card.inputs) or any(case.value for case in card.work_hh) or card.hours_out is not None
    return card.standing is None and (card.stages is not None or asks or isinstance(card.doer, ByParty))
