"""What the save keeps of the town mixes."""
from dataclasses import dataclass

from ...design.ids import CrewId


@dataclass(frozen=True)
class TownMix:
    """A crew that the player makes: its day is in Economy.days under its id, and its people are in Economy.placed."""

    id: CrewId
    name: str
    """Empty: the game names it."""


@dataclass(frozen=True)
class TownMixes:
    rows: tuple[TownMix, ...]
    """In the order they were made. The first of all is there without a row, until the player names it (placing/town_mixes.py)."""
    newest: int
    """The highest number an id has had, so that none is used twice."""


NO_TOWN_MIXES = TownMixes((), 1)
