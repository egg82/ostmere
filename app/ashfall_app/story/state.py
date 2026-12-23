"""The story's share of a save, and what it says."""
from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum

from ..design.conditions import Value
from ..design.ids import BeatId, StateId
from ..engine.core.ids import AnswerId, CardId, LineKey, OfferId


@dataclass(frozen=True)
class Since:
    """When something happened, by the save's two counts. `days:` is dawns since, `visited:` is visited days since."""

    dawn: int
    visited: int


@dataclass(frozen=True)
class Asked:
    """A question on screen."""

    first: Since
    again: bool = False
    shown: bool = False
    """Its card has been on screen, so going past it can count (EN28)."""


class Reply(Enum):
    YES = "yes"
    NO = "no"
    LEFT = "left"


@dataclass(frozen=True)
class Answered:
    answer: AnswerId | None
    """The first answer, or None if it was left. How things stand now is in the question's states."""
    reply: Reply
    at: Since
    changed: bool = False


@dataclass(frozen=True)
class Said:
    """A line as the player saw it: numbers filled, never filled again (EN80)."""

    line: LineKey
    text: str
    dawn: int


class Season(Enum):
    COUNTING = "counting"
    HELD = "held"


@dataclass(frozen=True)
class SeasonClock:
    """Which season it is is the state `season`. This is only its clock."""

    turned: Since
    ends_dawn: int | None
    """The dawn a sign's count runs out, None before a sign."""
    phase: Season
    turns: int


@dataclass(frozen=True)
class Scene:
    """A scene as the visit picked it, its versions chosen and its numbers filled."""

    beat: BeatId
    lines: tuple[Said, ...]


@dataclass(frozen=True)
class Story:
    states: Mapping[StateId, Value]
    """Only what something set. A worked-out state is never here."""
    fixed: Mapping[StateId, Value]
    """What each `fixed` rule gave as it stopped (EN9)."""
    seen: Mapping[BeatId, Since]
    """Stamped when a scene's last line has shown, not when it was picked."""
    unshown: tuple[Scene, ...]
    """Picked and not yet seen to the end, in the order they play. A reopened page starts them again as they are (SC7)."""
    owed: tuple[tuple[CardId, int], ...]
    """Stages finished whose scene hasn't played, oldest first."""
    asked: Mapping[OfferId, Asked]
    answered: Mapping[OfferId, Answered]
    since: Mapping[str, Since]
    """First time for a beat or question, last finish for a card, and `start`."""
    said: frozenset[LineKey]
    """Lines that play once a game."""
    journal: tuple[Said, ...]
    season: SeasonClock
    last_return: LineKey | None
    """The opener of the last coming-home scene (EN26)."""
