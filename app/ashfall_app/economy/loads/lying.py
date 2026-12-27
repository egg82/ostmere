"""What lies on a job that is started a load at a time. The save keeps it as a count beside the stores, which the job's pace runs down, so
that whatever changes the pace acts on the load under way."""
from collections.abc import Mapping
from fractions import Fraction

from ...design.cards import Card
from ...design.catalogue import Catalogue
from ...design.parts.carried import Keeps
from ...engine.core.ids import CardId, StoreId
from ...engine.core.segments import Segment
from ..state import CardState


def by_load(card: Card) -> bool:
    """A tap or a rule starts it, nobody's hands are on it, and it stops when its load is done."""
    return card.standing is not None and card.standing.load is not None


def count_of(card: Card | CardId) -> StoreId:
    """The name of its count. No store of the sheets has a colon in its name."""
    return StoreId(f"load:{card.id if isinstance(card, Card) else card}")


def lies(stores: Mapping[StoreId, Segment], card: Card) -> int:
    """How much of its load is left, in engine units of the first thing it takes."""
    return stores[count_of(card)].start_value if count_of(card) in stores else 0


def works(stores: Mapping[StoreId, Segment], card: Card) -> bool:
    """It has something to work on, as far as its load goes."""
    return not by_load(card) or lies(stores, card) > 0


def handed_over(cards: Mapping[CardId, CardState], catalogue: Catalogue, card: Card) -> CardState | None:
    """The round of the opening that was under way at the hand-over, as the load that lies on this job (ruling 929)."""
    was = (cards.get(CardId(row.id)) for row in catalogue.carried if row.keeps is Keeps.CARD and row.to == card.id)
    return next((state for state in was if state and state.ends is not None), None)


def dries_until(cards: Mapping[CardId, CardState], catalogue: Catalogue, card: Card) -> int | None:
    """That load ends when its round was to end."""
    was = handed_over(cards, catalogue, card)
    return was.ends if was else None


def draws_on(card: Card) -> tuple[tuple[StoreId, Fraction], ...]:
    """What it takes as it runs: its stores, or its load, which took them as it was laid."""
    assert card.standing is not None
    return ((count_of(card), card.standing.takes[0][1]),) if by_load(card) else card.standing.takes
