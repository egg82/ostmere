"""What the page says was seen, as it stands now: a card, to be kept as the player last saw it (SC22), the pages of the Book and whom the
town's picture draws."""
from collections.abc import Mapping

from ...design.cards import Card
from ...design.catalogue import Catalogue
from ...design.ids import PersonId
from ...economy.cards import Wait, asks, is_open, state_of, waits
from ...economy.stages import goes, reached, under_way
from ...economy.stores import Town
from ...engine.core.ids import CardId, LineKey
from ..joint import facts_of
from ..known import Seam
from ..page import CardLook
from ..save import Save
from .book import book
from .desk import desk
from .leads import NOWHERE
from .people import PAGE, known_now


def card_looks(save: Save, catalogue: Catalogue, cards: tuple[CardId, ...]) -> Mapping[CardId, CardLook]:
    """Those of `cards` that are open, and the lines of a mix that are there to be used. Any other id is left out."""
    if not cards:
        return {}
    seam = Seam()
    town = seam.town(save.economy, catalogue, facts_of(save, catalogue, seam))
    return {c: _look(town, card) for c in cards if (card := catalogue.cards.get(c)) and (is_open(town, card) or not goes(card) and town.facts.holds(card.when))}


def pages_there(save: Save, catalogue: Catalogue, pages: tuple[str, ...]) -> frozenset[str]:
    """Those of `pages` that the Book has. Any other id is left out, so a page can't fill the save."""
    if not pages:
        return frozenset()
    return frozenset(pages) & {there.page for part in book(desk(save, catalogue, Seam()), NOWHERE) for there in part.pages}


def people_read(save: Save, catalogue: Catalogue, pages: frozenset[str]) -> Mapping[PersonId, tuple[LineKey, ...]]:
    """What was known of whoever's page is among `pages`."""
    return known_now(desk(save, catalogue, Seam()), pages) if any(page.startswith(PAGE) for page in pages) else {}


def people_drawn(save: Save, catalogue: Catalogue, people: frozenset[PersonId]) -> frozenset[PersonId]:
    """Those of `people` that the town's picture draws. Any other id is left out: it would be met without having been seen."""
    if not people:
        return frozenset()
    there = desk(save, catalogue, Seam()).town_picture
    return people & {f.person for f in there.figures} if there else frozenset()


def _look(town: Town, card: Card) -> CardLook:
    return CardLook(reached(state_of(town.economy, card.id), card), dict(asks(town, card, None)), could_start(town, card))


def could_start(town: Town, card: Card) -> bool:
    """It isn't under way, and nothing but the player's tap is wanting."""
    state = state_of(town.economy, card.id)
    return goes(card) and not under_way(state) and state.trip is None and not set(waits(town, card)) - {Wait.TAP}
