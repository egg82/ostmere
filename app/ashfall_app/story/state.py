"""The story's share of a save, and what it says."""
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum

from ..design.conditions import Value
from ..design.ids import BeatId, EffectId, OutcomeId, StateId, StretchId
from ..engine.core.ids import AnswerId, CardId, LineKey, OfferId, StoreId


HANDED = "handover"
"""The stamp in Story.since of the hand-over (game/handover): it has been made."""
CREWS_JOBS = "crews_jobs"
"""The stamp of the one time that other crews' jobs were dropped from the mixes (economy/crews_mixes.py)."""
MIX_NAMES = "mix_names"
"""The stamp of the one time that a mix's given name was told from a typed one (economy/saying/mix_names.py)."""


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
    seen: Since | None = None
    """When its card was first on screen. The day before it can be left counts from then (EN28)."""
    last_visit: bool = False
    """A visit a day or more after that has begun, and it can still be answered. It is left as the next one opens."""


class Reply(Enum):
    YES = "yes"
    NO = "no"
    LEFT = "left"


@dataclass(frozen=True)
class Answered:
    answer: AnswerId | None
    """The last one given, or None if it was left. The first is the question's own state, and how things are now is in the states
    the answers set."""
    reply: Reply
    at: Since
    """When it was answered or left. A change doesn't move it, and an answer to a second asking does."""
    changed: bool = False
    asked_again: bool = False
    """Its second asking is over, answered or gone past. There is no third (EN31)."""


@dataclass(frozen=True)
class Said:
    """A line as the player saw it: numbers filled, never filled again (EN80)."""

    line: LineKey
    text: str
    dawn: int
    """The day it is of: dawns since the hand-over, and -1 for the day before the one it was made on. It never changes."""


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
    """HELD with an `ends_dawn`: the count sits on its last day, for a scene of the old season or for the player."""
    turns: int
    looked_in: int
    """The last day before this one that somebody looked in on, by the count in `Since.dawn`."""


@dataclass(frozen=True)
class Scene:
    """A scene as the visit picked it, its versions chosen and its numbers filled."""

    beat: BeatId
    lines: tuple[Said, ...]
    moved: Mapping[StoreId, int] = field(default_factory=dict[StoreId, int])
    """What its gives and takes come to in each store, below 0 for out of it, in engine units, by design/scenes/moves.py, which the
    economy uses too. It is what the end of the scene shows and what a `gives:` or `takes:` sum prints."""
    first: bool = True
    """It hadn't played before, so the day it is read is the day `days:` counts from, but for one that landed at its instant."""
    piled: Mapping[StoreId, int] = field(default_factory=dict[StoreId, int])
    """The part of `moved` that went on into the open builds' piles. The rest is what `view` holds back from the stores until the
    end of the scene (SC7)."""
    was: Mapping[StateId, Value] = field(default_factory=dict[StateId, Value])
    """What each state that the scene and its lines set was before them, if something had set it. `view` shows these until the end of
    the scene (SC7)."""
    unset: frozenset[StateId] = frozenset()
    """Those they set that nothing had."""


@dataclass(frozen=True)
class Finish:
    """A card's stage that is done and not yet told."""

    card: CardId
    stage: int
    outcome: OutcomeId | None
    at: int
    """Seconds since the save began."""
    pays: frozenset[EffectId] | None = None
    """Those of the card's pays that were settled as the stage started. None: each is judged now, after the marks."""


@dataclass(frozen=True)
class Result:
    """A finish as the visit tells it."""

    finish: Finish
    lines: tuple[Said, ...]
    after: BeatId | None = None
    """The scene that it plays after, until that has been read to its end: the last its stage brought, for lines with `after_scene`, or the
    one the job ended by. None waits for no scene but those that happened before it (EN22, EN24)."""


@dataclass(frozen=True)
class Progress:
    """How far one visit has got. Each `arrive` gives it and the next one takes it; it is never saved."""

    picks: tuple[BeatId, ...]
    """Scenes still to play, in order, all of them picked as the visit began. One that another scene opened isn't here and waits
    for the next visit, unless it is `at_once`."""
    played: tuple[BeatId, ...] = ()
    """In order. No scene plays twice in a visit."""
    said: tuple[LineKey, ...] = ()
    """Talk, notes and raid lines."""
    late: tuple[Finish, ...] = ()
    """Those whose lines after the scene are still to be told in this visit."""


@dataclass(frozen=True)
class RaidTold:
    """The raids since the last look, as the visit tells them: in one line, among the jobs that ended."""

    lines: tuple[Said, ...]
    at: int
    """When the last of them came, in seconds since the save began."""


@dataclass(frozen=True)
class RaidSaid:
    """A raid line that has been picked and not yet been on screen."""

    line: LineKey
    raids: int
    """How many of the economy's RaidState.untold it tells, oldest first."""


@dataclass(frozen=True)
class Story:
    states: Mapping[StateId, Value]
    """Only what something set. A worked-out state is never here."""
    fixed: Mapping[StateId, Value]
    """What each `fixed` rule gave as it stopped (EN9)."""
    seen: Mapping[BeatId, Since]
    """The first time, or since the scene was started afresh. Stamped as a visit picks the scene, so `seen:` holds from then, and
    again by `shown`, so its day is the day it was read."""
    unshown: tuple[Scene, ...]
    """Picked and not yet seen to the end, in the order they play. A reopened page starts them again as they are (SC7)."""
    owed: tuple[Finish, ...]
    """Oldest first. Each stays until its lines have been told and none of its stage's scenes is to come, or coming home has named it."""
    asked: Mapping[OfferId, Asked]
    answered: Mapping[OfferId, Answered]
    since: Mapping[str, Since]
    """First time for a question, last finish for a card, `start` and HANDED. A beat's is in `seen`."""
    stages: Mapping[str, Since]
    """When each stage in Catalogue.dated was last done, by design/scenes/landing.stage_name. story/steps.card_done alone writes it."""
    said: frozenset[LineKey]
    """Lines that play once a game."""
    journal: tuple[Said, ...]
    season: SeasonClock
    last_return: LineKey | None
    """The opener of the last coming-home scene (EN26), None if it had none."""
    opened: frozenset[StretchId] = frozenset()
    """Stretches whose `opens` has held (EN1)."""
    ended: frozenset[StretchId] = frozenset()
    """Of those, the ones whose `ends` has held."""
    dropped: frozenset[BeatId] = frozenset()
    """Scenes that waited as a stretch that `drops_waiting` opened (ruling 340). One that repeats leaves as its `when` stops
    holding."""
    raid_turns: Mapping[LineKey, int] = field(default_factory=dict[LineKey, int])
    """How often each raid line has been on screen, for the lines to take turns by."""
    raid_waits: RaidSaid | None = None
    landed: tuple[Scene, ...] = ()
    """Played at their instant and not yet told, in the order they landed (ruling 460). A visit moves each to `unshown`."""
    worded: tuple[Finish, ...] = ()
    """Those of `owed` whose lines have been told, and that stay for a scene that waits for another day."""

    @property
    def to_tell(self) -> bool:
        """Something has happened that the next request may tell, whether or not it begins a visit."""
        return bool(self.owed or self.landed)

    @property
    def unread(self) -> tuple[Scene, ...]:
        """Every scene that has done what it does and hasn't been read to its end."""
        return *self.unshown, *self.landed
