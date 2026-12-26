"""The `game:` names of the carts and of the cold post."""
from collections.abc import Callable, Mapping
from fractions import Fraction

from ...design.conditions import Fact
from ...design.saying.sums import Answer, NoNumber
from .asked import TownAsked

SIXTH = 5
"""Nights from the morning of the news, which follows the first after the hold, to the sixth: iii-5's `sold` waits `days:news>=5`."""


def _nights_to_sixth(town: TownAsked) -> Answer:
    days = town.facts.value((Fact.DAYS, "news"))
    if not isinstance(days, int):
        raise NoNumber("the news hasn't come")
    return Fraction(max(0, SIXTH - days))


ROAD: Mapping[str, Callable[[TownAsked], Answer]] = {"nights_to_sixth": _nights_to_sixth}
