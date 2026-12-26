"""The jobs on somebody's day, read off the hours that the economy gives them: one that has all of them goes before their own mix
(781), and one with a part is a line of the day like the others (807)."""
from dataclasses import dataclass
from fractions import Fraction

from ...design.ids import PersonId
from ...engine.core.ids import CardId
from ..hands.bar import bar_of
from ..shares import WHOLE, Table, Worker
from ..stores import Town
from .parties import busy_with


@dataclass(frozen=True)
class Jobs:
    whole: CardId | None = None
    """One that they are out on, or that ends and has every hour of their day."""
    parts: tuple[tuple[CardId, Fraction], ...] = ()
    """The others that get hours, each with its part of the day."""


def jobs_of(town: Town, workers: tuple[Worker, ...], table: Table, who: PersonId) -> Jobs:
    """For anybody but the player, whose own is `Day.tap`."""
    bar = bar_of(town, workers, table, who)
    if bar is None:
        return Jobs()
    cards = town.plan.catalogue.cards
    out = busy_with(town.economy, town.plan.catalogue, who)
    on = tuple((card, n) for card, n in bar.lines.items() if n and not cards[card].standing)
    for card, n in on:
        if n == WHOLE and (card == out or cards[card].stages is not None):
            return Jobs(card)
    return Jobs(None, on)
