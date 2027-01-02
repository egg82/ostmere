"""A share of a mix that starts a card. In the opening, one of the player's own, for those with no count that take the hands (ruling 454).
After it, one of anybody's day, for a job whose start is the player's (SC81) and for an everyday one that takes something as it begins
(857 b). Every other card waits for its tap."""
from fractions import Fraction

from ...design.cards import Again, ByCrew, Card
from ...design.ids import OPENING, PLAYER
from ...engine.core.ids import CardId
from ..stages import players_start, runs_by_tap, started_once, takes_hands, takes_to_begin, under_way
from ..state import UNTOUCHED, Day
from ..stores import Town
from .mixes import Shares, has_share, runs, shares_of


def can_share(card: Card) -> bool:
    return card.stretch == OPENING and card.stages is None and card.again is Again.TAP and isinstance(card.doer, ByCrew) and not card.passes


def by_share(town: Town, card: Card) -> bool:
    """It needs no tap now."""
    if players_start(card) or takes_to_begin(card):
        from .people import folk_of  # deferred: people -> cards -> here
        return has_share(town, PLAYER, card.id) or any(card.id in shares_of(town, now.mix) for who in town.economy.days if who != PLAYER for now in folk_of(town).runs_of(who))
    return can_share(card) and has_share(town, PLAYER, card.id)


def share_set(town: Town, card: CardId) -> Fraction:
    return player_shares(town).get(card, Fraction(0))


def player_shares(town: Town) -> Shares:
    """Of the mix that the player's day runs, or goes back to when a tap or a rule's job lets go of their hands."""
    return shares_of(town, runs(town, PLAYER).mix or town.economy.days.get(PLAYER, Day(None)).active)


def lent(town: Town, card: Card) -> bool:
    """A share began its bar, or a cure cut in on it, or it is an everyday job that any hands begin (854), or a stage that the
    player's hands aren't on: a tap can still give the bar all of the hands."""
    state = town.economy.cards.get(card.id, UNTOUCHED)
    if started_once(card):
        free = town.economy.days.get(PLAYER, Day(None)).tap != card.id
    else:
        free = not state.tapped
    return free and takes_hands(card, town.facts) and (under_way(state) or runs_by_tap(card))
