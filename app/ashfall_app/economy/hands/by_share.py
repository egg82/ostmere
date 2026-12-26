"""A share of a mix that starts a card. In the opening, one of the player's own, for those with no count that take the hands (ruling 454).
After it, one of anybody's day, for a job whose start is the player's (SC81) and for an everyday one that takes something as it begins
(857 b). Every other card waits for its tap."""
from ...design.cards import Again, ByCrew, Card
from ...design.conditions import Facts
from ...design.ids import OPENING, PLAYER
from ..stages import players_start, runs_by_tap, takes_hands, takes_to_begin, under_way
from ..state import CardState
from ..stores import Town
from .mixes import has_share


def can_share(card: Card) -> bool:
    return card.stretch == OPENING and card.stages is None and card.again is Again.TAP and isinstance(card.doer, ByCrew) and not card.passes


def by_share(town: Town, card: Card) -> bool:
    """It needs no tap now."""
    if players_start(card) or takes_to_begin(card):
        return any(has_share(town, who, card.id) for who in town.economy.days)
    return can_share(card) and has_share(town, PLAYER, card.id)


def lent(state: CardState, card: Card, facts: Facts) -> bool:
    """A share began its bar, or a cure cut in on it, or it is an everyday job that any hands begin (854): a tap can still give the bar all
    of the hands."""
    return takes_hands(card, facts) and (under_way(state) or runs_by_tap(card)) and not state.tapped
