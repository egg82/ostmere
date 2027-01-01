"""A card that goes again by itself, so long after its last party left (EN89), while somebody still looks in (EN90)."""
from dataclasses import replace
from fractions import Fraction

from ...design.cards import Card
from ...design.catalogue import Catalogue
from ..stages import goes_again, under_way
from ..state import UNTOUCHED, CardState, Economy

DAY = 86_400
LAPSE = 7 * DAY
"""With no visit for so long, none leaves until the next (EN90)."""
SEEN_AT = "visited_at"
"""A tally: when the last visit began. A save that has none waits for one."""


def stamped(economy: Economy) -> Economy:
    return replace(economy, tallies={**economy.tallies, SEEN_AT: economy.time})


def not_yet(economy: Economy, catalogue: Catalogue, card: Card) -> bool:
    """It goes by itself, and its days aren't over, or it has been too long since a visit."""
    state = economy.cards.get(card.id, UNTOUCHED)
    if not goes_again(state, card):
        return False
    visit = economy.tallies.get(SEEN_AT)
    return visit is None or economy.time >= visit + LAPSE or economy.time < _due(catalogue, card, state)


def called_off(state: CardState, card: Card) -> bool:
    """It went by itself until the player took its people off. Nothing is put by for it."""
    return goes_again(state, card) and state.next_party is None


def puts_by(economy: Economy, catalogue: Catalogue, card: Card) -> bool:
    """Its pile may fill now: neither between two goes, nor lapsed, nor stopped."""
    return not not_yet(economy, catalogue, card) and not called_off(economy.cards.get(card.id, UNTOUCHED), card)


def goes_at(economy: Economy, catalogue: Catalogue, card: Card) -> int | None:
    """When it next goes by itself (EN89). None for one that doesn't, is out, has had its days or is stopped."""
    state = economy.cards.get(card.id, UNTOUCHED)
    if not goes_again(state, card) or state.trip or called_off(state, card):
        return None
    return due if (due := _due(catalogue, card, state)) > economy.time else None


def coming(economy: Economy, catalogue: Catalogue) -> list[int]:
    """The instants ahead at which one of these has had its days, or has been too long without a visit."""
    found = list[int]()
    for card, state in economy.cards.items():
        job = catalogue.cards[card]
        if goes_again(state, job) and not under_way(state):
            lapses = [visit + LAPSE] if (visit := economy.tallies.get(SEEN_AT)) is not None else []
            found += [at for at in (_due(catalogue, job, state), *lapses) if at > economy.time]
    return found


def _due(catalogue: Catalogue, card: Card, state: CardState) -> int:
    assert card.between is not None
    days = catalogue.effects[card.between].amount
    assert isinstance(days, Fraction)
    return 0 if state.last_trip is None else state.last_trip.left_at + int(days * DAY)
