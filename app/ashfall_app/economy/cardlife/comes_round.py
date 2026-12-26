"""A card that goes again by itself, so long after its last party left (EN89), while somebody still looks in (EN90)."""
from dataclasses import replace
from fractions import Fraction

from ...design.cards import Card
from ..stages import goes_again, under_way
from ..state import CardState, Economy
from ..stores import Town

DAY = 86_400
LAPSE = 7 * DAY
"""With no visit for so long, none leaves until the next (EN90)."""
SEEN_AT = "visited_at"
"""A tally: when the last visit began. A save that has none waits for one."""


def stamped(economy: Economy) -> Economy:
    return replace(economy, tallies={**economy.tallies, SEEN_AT: economy.time})


def not_yet(town: Town, card: Card) -> bool:
    """It goes by itself, and its days aren't over, or it has been too long since a visit."""
    state = town.economy.cards.get(card.id, CardState())
    if not goes_again(state, card):
        return False
    visit = town.economy.tallies.get(SEEN_AT)
    return visit is None or town.economy.time >= visit + LAPSE or town.economy.time < _due(town, card, state)


def coming(town: Town) -> list[int]:
    """The instants ahead at which one of these has had its days."""
    found = list[int]()
    for card, state in town.economy.cards.items():
        job = town.plan.catalogue.cards[card]
        if goes_again(state, job) and not under_way(state) and (due := _due(town, job, state)) > town.economy.time:
            found.append(due)
    return found


def _due(town: Town, card: Card, state: CardState) -> int:
    assert card.between is not None
    days = town.plan.catalogue.effects[card.between].amount
    assert isinstance(days, Fraction)
    return 0 if state.last_trip is None else state.last_trip.left_at + int(days * DAY)
