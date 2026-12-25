"""The marks of a journal page (design 84)."""
from enum import Enum


class LineMark(Enum):
    """What a journal line may leave on its page."""

    BLOOD = "blood"
    SOOT = "soot"
    WATER = "water"
    MUD = "mud"


class PageMark(Enum):
    """A line's `mark`, or what a page with none may have: the charcoal's own."""

    BLOOD = LineMark.BLOOD.value
    SOOT = LineMark.SOOT.value
    WATER = LineMark.WATER.value
    MUD = LineMark.MUD.value
    SMUDGE = "smudge"
    INK = "ink"
