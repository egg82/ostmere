"""The story's share of a save, and what it says."""
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum

from ..design.conditions import Value
from ..design.ids import BeatId, OutcomeId, StateId
from ..engine.core.ids import AnswerId, CardId, LineKey, OfferId, StoreId


@dataclass(frozen=True)
class Since:
    """When something happened, by the save's two counts. `days:` is dawns since, `visited:` is visited days since. `dawn` is the story's
    count, Calendar.days, which waits for the player after the ending."""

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
    moved: Mapping[StoreId, int] = field(default_factory=dict[StoreId, int])
    """What its gives and takes came to in each store, below 0 for out of it, in engine units. The story picks a scene before
    they are applied, so `game` writes this from economy's Step.moved. It is what the end of the scene shows, what a `gives:` or
    `takes:` sum prints, and what `view` holds back until then."""


@dataclass(frozen=True)
class Finish:
    """A card's stage that is done and not yet told."""

    card: CardId
    stage: int
    outcome: OutcomeId | None
    at: int
    """Seconds since the save began."""


@dataclass(frozen=True)
class Result:
    """A finish as the visit tells it."""

    finish: Finish
    lines: tuple[Said, ...]


@dataclass(frozen=True)
class Progress:
    """How far one visit has got. Each `arrive` gives it and the next one takes it; it is never saved."""

    seen: frozenset[BeatId]
    """What had been seen when the visit began."""
    could: frozenset[BeatId]
    """Scenes whose `when` held when the visit began. One that isn't here was opened by another in this visit and waits for the
    next, unless it is `at_once`. It covers a scene opened by a state another scene set, which `seen` can't show."""
    home: bool = False
    """Coming home has played, or this visit has none."""
    played: tuple[BeatId, ...] = ()
    """In order. What counts towards the visit's limit is worked out from each beat."""
    said: tuple[LineKey, ...] = ()
    """Talk, notes and raid lines."""


@dataclass(frozen=True)
class Story:
    states: Mapping[StateId, Value]
    """Only what something set. A worked-out state is never here."""
    fixed: Mapping[StateId, Value]
    """What each `fixed` rule gave as it stopped (EN9)."""
    seen: Mapping[BeatId, Since]
    """Stamped as a visit picks the scene, so `seen:` holds from then, and again by `shown`, so its day is the day it was read."""
    unshown: tuple[Scene, ...]
    """Picked and not yet seen to the end, in the order they play. A reopened page starts them again as they are (SC7)."""
    owed: tuple[Finish, ...]
    """Oldest first. Each stays until its scene and its result line have been told, or coming home has named it."""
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
