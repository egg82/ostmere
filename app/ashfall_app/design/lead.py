"""Where a goal, what is waiting and a note lead, as the sheets say it (format.md, `leads`)."""
from dataclasses import dataclass
from enum import Enum


class LeadTo(Enum):
    """What a goal, a waiting line or a note leads to (SC2), by the sheets' word for it."""

    CARD = "card"
    OFFER = "offer"
    PLACE = "place"
    TAB = "tab"


@dataclass(frozen=True)
class Lead:
    to: LeadTo
    id: str
