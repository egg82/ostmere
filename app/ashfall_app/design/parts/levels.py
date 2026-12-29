"""The amount that sets a state."""
from dataclasses import dataclass
from enum import Enum
from fractions import Fraction


class Measures(Enum):
    """What a level is of."""

    STORE = "store"
    SKILL = "skill"
    PRACTICE = "practice"
    """Of a skill too, in the hand-hours the player has put into it."""
    NEED = "need"
    RUNNING = "running"
    """1 while the card has hands on it, somebody out or a stage that passes by itself, else 0."""
    RULES = "rules"
    """How many rules the player has made for a crew."""


@dataclass(frozen=True)
class Level:
    """The amount that sets a state, and the one that ends it. Between the two the state stays as it was."""

    measures: Measures
    of: str
    """The store, skill, need, card or crew."""
    at_most: bool
    """It is set at `level` and under, and ends above `ends`. Else it is set at `level` and over, and ends below `ends`."""
    level: Fraction
    ends: Fraction | None
    """None where the state ends as soon as `level` doesn't hold."""
