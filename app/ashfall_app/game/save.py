"""The save document. One JSON object, `format` first. Loading reads it as it is: nothing in it is replayed or worked out again."""
from dataclasses import dataclass

from ..economy.state import Economy
from ..story.state import Story

SAVE_FORMAT = 1
"""Raised only when a field changes meaning or shape, with a step that turns the old form into the new. A new field with a
default needs no step."""


class SaveFormatError(ValueError):
    """Not a save, or one of a later release than this one."""


@dataclass(frozen=True)
class Calendar:
    """Dawns and visits. A dawn is every 86,400 seconds from `first_dawn`."""

    first_dawn: int
    """The first dawn, in seconds since the save began, from the time zone given to new_save. It doesn't move."""
    dawns: int
    visits: int
    visited_days: tuple[int, ...]
    """The dawn count on each day looked in, oldest first."""
    last_seen: int
    """When the page last asked for anything, for the hour that makes a new visit."""
    away: int = 0
    just_back: bool = False
    """Both are this visit's, and stand until the next."""


@dataclass(frozen=True)
class Save:
    format: int
    seed: int
    """Chosen by the caller at new_save. Every roll comes from it and the thing rolled for."""
    made_under: str
    """The catalogue digest it was last written with, for reports."""
    actions: int
    """How many actions it holds. An action names the count it was made against (EN78)."""
    calendar: Calendar
    economy: Economy
    story: Story


def encode(save: Save) -> str:
    """Canonical JSON: equal saves give equal text."""
    raise NotImplementedError


def decode(text: str) -> Save:
    """Raises SaveFormatError. An id the catalogue has lost is kept as it is, and nothing reads it."""
    raise NotImplementedError
