"""The finished jobs that have a name, for the Book's Done and a place's past."""
from collections.abc import Iterator

from ....design.cards import Card
from ....economy.cards import state_of
from ....economy.stages import finished, unlisted
from ..desk import Desk


def done(d: Desk) -> Iterator[tuple[Card, str]]:
    """Each with its name, in the catalogue's order."""
    for card in d.catalogue.cards.values():
        if finished(state_of(d.at.town.economy, card.id), card) and not unlisted(card) and (name := d.card_name(card.id)):
            yield card, name
