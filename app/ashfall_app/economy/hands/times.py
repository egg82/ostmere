"""How often a card that repeats was done. One with a bar of its own counts its stages. A line of the mix has none, so what the player's
hands put in is kept, and a round is each whole bar of it, however the work was asked for."""
from ...design.cards import Again, Card
from ...design.conditions import Facts
from ...design.ids import PLAYER
from ...engine.core.units import RATE_SCALE
from ..cards import state_of
from ..settling.spans import reaches
from ..state import Economy
from ..stores import Town
from .line_runs import Each, bar_now, put_in, rate_of, running, whole

WORKED = "worked:"
"""A tally by line that has a bar: thousandths of a hand-second that the player has put in, at the pace of its skill."""


def worked_at(town: Town, each: Each, to: int) -> dict[str, int]:
    cards, tallies = town.plan.catalogue.cards, town.economy.tallies
    return {WORKED + card: tallies.get(WORKED + card, 0) + more for card in each.get(PLAYER, {})
            if cards[card].standing and whole(cards[card], town.facts) and (more := put_in(town, each, card, to))}


def round_now(town: Town, each: Each, card: Card) -> tuple[int, int] | None:
    """The hand-seconds done of the round that the player's mix is on, and when it ends. None where the mix has no hands on the line."""
    now, rate = town.economy.time, rate_of(town, each, card.id)
    if times_done(town.economy, card, town.facts) is None or card.standing is None or rate <= 0 or running(town.economy) or bar_now(town.economy):
        return None
    bar = whole(card, town.facts)
    done = town.economy.tallies.get(WORKED + card.id, 0) % bar
    ends = reaches(rate, now, bar - done)
    return None if ends is None else (done // RATE_SCALE, ends)


def times_done(economy: Economy, card: Card, facts: Facts) -> int | None:
    """None for a card that doesn't repeat by the player's own hand."""
    if card.stages is not None or card.again is not Again.TAP:
        return None
    if card.standing is None:
        return state_of(economy, card.id).stage
    return economy.tallies.get(WORKED + card.id, 0) // bar if (bar := whole(card, facts)) else None
