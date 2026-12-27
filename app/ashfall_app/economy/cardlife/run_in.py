"""Every round of an everyday job takes as long as its work, the first as the hundredth. A save from when the first four by hand were short
may have one under way, and it runs out as it was: the hands count for as many times more while they are on it."""
import math
from dataclasses import replace
from fractions import Fraction

from ...design.cards import Card
from ...design.ids import PLAYER
from ...engine.core.ids import CardId
from ..stages import runs_by_tap
from ..state import Day, Economy


def short_of(economy: Economy, card: Card) -> int | None:
    """The seconds of the short round of the line that such a save has under way. Only a line of which an hour of hands makes more than
    one thing had any."""
    if card.standing is None or not runs_by_tap(card) or card.standing.makes[0][1] <= 1:
        return None
    return economy.short_rounds.get(card.id)


def not_short(economy: Economy, card: CardId) -> Economy:
    """The line's next round is a whole one."""
    return replace(economy, short_rounds={name: n for name, n in economy.short_rounds.items() if name != card})


STEPS = ((10, 6), (20, 12), (30, 24))
"""A step for each so many minutes of a stage's work, and no more than so many of them."""


def steps(work: Fraction) -> int:
    """The equal steps that a stage of so many hand-hours has, each a tap (SC23): one for each hour, or more where `STEPS` has more."""
    return max(math.ceil(work), *(min(math.ceil(work * 60 / minutes), most) for minutes, most in STEPS))


def ran_out(economy: Economy, card: CardId) -> Economy:
    """The line's run is done. A short round goes with it if the player's hands were on it by a tap."""
    return not_short(economy, card) if economy.days.get(PLAYER, Day(None)).tap == card else economy
