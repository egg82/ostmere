"""A share of the player's mix that starts a card. Only the opening's, of those with no count that take the hands: every other card
waits for its tap (ruling 454)."""
from ...design.cards import Again, ByCrew, Card
from ...design.conditions import Facts
from ...design.ids import OPENING, PLAYER
from ..stages import takes_hands, under_way
from ..state import CardState
from ..stores import Town
from .mixes import has_share


def can_share(card: Card) -> bool:
    return card.stretch == OPENING and card.stages is None and card.again is Again.TAP and isinstance(card.doer, ByCrew) and not card.passes


def by_share(town: Town, card: Card) -> bool:
    """It needs no tap now."""
    return can_share(card) and has_share(town, PLAYER, card.id)


def lent(state: CardState, card: Card, facts: Facts) -> bool:
    """A share began its bar, or a cure cut in on it, so a tap can still give the bar all of the hands."""
    return takes_hands(card, facts) and under_way(state) and not state.tapped
