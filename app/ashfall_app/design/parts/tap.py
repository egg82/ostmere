"""What a tap on a line waits for, and where a goal, what is waiting and a note lead (format.md, `leads`)."""
from dataclasses import dataclass
from enum import Enum


@dataclass(frozen=True)
class Tap:
    """What the player taps before the line goes on. Both are None where the sheet says only that it waits."""

    name: str | None = None
    spot: str | None = None


class LeadTo(Enum):
    """What a goal, a waiting line or a note leads to (SC2), by the sheets' word for it."""

    CARD = "card"
    OFFER = "offer"
    PLACE = "place"
    TAB = "tab"


@dataclass(frozen=True)
class Lead:
    to: LeadTo
    ids: tuple[str, ...]
    """One, or several cards: it leads to the first of them that is on screen."""
