"""A card as it stands now, to be kept as the player last saw it (SC22)."""
from collections.abc import Mapping

from ..design.cards import Card
from ..design.catalogue import Catalogue
from ..economy.cards import Wait, asks, is_open, state_of, waits
from ..economy.stages import goes, under_way
from ..economy.stores import Town
from ..engine.core.ids import CardId
from .joint import facts_of
from .known import Seam
from .page import CardLook
from .save import Save


def card_looks(save: Save, catalogue: Catalogue, cards: tuple[CardId, ...]) -> Mapping[CardId, CardLook]:
    """Those of `cards` that are open. Any other id is left out."""
    if not cards:
        return {}
    seam = Seam()
    town = seam.town(save.economy, catalogue, facts_of(save, catalogue, seam))
    return {c: _look(town, catalogue.cards[c]) for c in cards if c in catalogue.cards and is_open(town, catalogue.cards[c])}


def _look(town: Town, card: Card) -> CardLook:
    state = state_of(town.economy, card.id)
    idle = goes(card) and not under_way(state) and state.trip is None
    return CardLook(state.stage, dict(asks(town, card, None)), idle and not set(waits(town, card)) - {Wait.TAP})
