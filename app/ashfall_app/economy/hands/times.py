"""How often a card that repeats was done. One with a bar of its own counts its stages. A line of the mix has none, so what the player's
hands put in is kept, and a round is each whole bar of it, however the work was asked for."""
from collections.abc import Mapping

from ...design.cards import Again, Card
from ...design.conditions import Facts
from ...design.ids import PLAYER
from ..cards import state_of
from ..state import Economy
from ..stores import Town
from .line_runs import Each, put_in, whole

WORKED = "worked:"
"""A tally by line that has a bar: thousandths of a hand-second that the player has put in, at the pace of its skill."""


def worked_at(town: Town, each: Each, to: int) -> dict[str, int]:
    cards, tallies = town.plan.catalogue.cards, town.economy.tallies
    return {WORKED + card: tallies.get(WORKED + card, 0) + more for card in each.get(PLAYER, {})
            if cards[card].standing and whole(cards[card], town.facts) and (more := put_in(town, each, card, to))}


def times_done(economy: Economy, card: Card, facts: Facts) -> int | None:
    """None for a card that doesn't repeat by the player's own hand."""
    if card.stages is not None or card.again is not Again.TAP:
        return None
    if card.standing is None:
        return state_of(economy, card.id).stage
    return economy.tallies.get(WORKED + card.id, 0) // bar if (bar := whole(card, facts)) else None
