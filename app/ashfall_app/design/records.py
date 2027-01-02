"""The story's records as the catalogue holds them. A field's meaning is the one in content/reset/sheets/format.md; only what
the compiled form changes is said here."""
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum
from fractions import Fraction

from ..engine.core.ids import AnswerId, CardId, LineKey, OfferId, StoreId
from .cards import Sets
from .conditions import ALWAYS, Cases, Condition, Value
from .effects import Changed, Bound, CardTarget, Effect, PersonTarget
from .ids import BeatId, EffectId, PersonId, PlaceId, StateId, StretchId, SumId
from .parts.levels import Level
from .parts.marks import LineMark
from .parts.tap import Lead, Tap


class StateKind(Enum):
    FLAG = "flag"
    CHOICE = "choice"
    COUNT = "count"


@dataclass(frozen=True)
class StateDef:
    id: StateId
    kind: StateKind
    values: tuple[str, ...]
    start: Value
    rule: Cases[Value] | None
    """Worked out when read, never saved (EN8), until `fixed` holds. None for a state something sets."""
    fixed: Condition | None = None
    measured: bool = False
    """The sheets' `odd` and `nightly`: the economy supplies it (economy/measures.py)."""
    nightly: tuple[Condition, Fraction] | None = None
    """The stones each night takes while the condition holds. The state is whether there were too few."""
    hushes: StretchId | None = None
    """The state's own stretch, if it hushes. While it holds, all daily talk waits, and every scene of an earlier stretch (EN12)."""
    on_board: str | None = None
    goes_out: Cases[tuple[EffectId, ...]] = ()
    """On a store's empty state: what burns from it, first to stop first."""
    stretch: StretchId = StretchId("")
    """The sheet it is in. "" for one the game gives (EN14), there from the first day."""
    level: Level | None = None
    """On a measured flag: the amount that sets it (economy/limits/levels.py)."""
    mark_of: PersonId | None = None
    """Whose lasting mark this flag is (EN107)."""
    ash: Mapping[str, int] = field(default_factory=dict[str, int])
    """On the season: by its values, how many times what falls in the opening is in the air."""
    waits: tuple[CardId, ...] = ()
    """The jobs that wait while it holds, with `waits_word`, a word of the state kind, as the reason."""
    waits_word: str = ""


@dataclass(frozen=True)
class OnVisit:
    light: bool
    """Only on the first visit after a night."""


@dataclass(frozen=True)
class OnStage:
    card: CardId
    stage: int


@dataclass(frozen=True)
class OnInstant:
    """It plays in the second its `when` first holds, page open or closed, and all it does happens then. Only the telling waits for a
    visit (ruling 460)."""


@dataclass(frozen=True)
class Move:
    """What a scene puts in a store or takes out. It takes only what is there (EN21)."""

    when: Condition
    store: StoreId
    amount: Fraction
    """Never negative. For `part` it is the part: 1 for `all`, 1/2 for `half`."""
    takes: bool
    part: bool = False
    leaves: Fraction = Fraction(0)
    upto: Bound | None = None
    """What an amount stops at: the room left in the store, or what is in it."""
    each: StateId | None = None
    """A count that `amount` is multiplied by, read as the scene plays."""
    inside: tuple[EffectId, ...] = ()
    """It comes out of a part of the store alone: whichever of these rates holds as the scene starts says what share is in it.
    `leaves` is still of the whole store."""


@dataclass(frozen=True)
class Clear:
    when: Condition
    scene: BeatId
    states: tuple[StateId, ...]


@dataclass(frozen=True)
class Beat:
    id: BeatId
    stretch: StretchId
    when: Condition
    lands: OnVisit | OnStage | OnInstant
    light: str
    who: tuple[PersonId, ...]
    place: PlaceId
    backdrop: Cases[str]  # the last always holds; read as the scene started, before what it sets, so it stays the same to its end
    sets: Sets
    at_once: bool = False
    repeats: bool = False
    says: StateId | None = None
    waits_for: tuple[PersonId, ...] = ()
    moves: tuple[Move, ...] = ()
    reopens: tuple[tuple[Condition, CardId], ...] = ()
    clears: tuple[Clear, ...] = ()
    hush: Condition = ALWAYS
    """That no later stretch's `hushes` state holds (EN12). Apart from `when`, since a result still waits for a scene that is only hushed (EN22)."""
    bill_from: Condition | None = None
    """What the bill of the season that this scene turns waits for. None: it is taken at the turn."""
    seats: str | tuple[str, ...] | None = None
    """A spot of every backdrop it can have, for those of `who` with none there; None: the picture's. Two: rows `who` sit in, face to face (614)."""
    heard: tuple[PersonId, ...] = ()  # those of `who` whom the scene only hears: not drawn, and only a line of theirs meets them (SC52)
    stands: Mapping[str, tuple[str, str | None]] = field(default_factory=dict[str, tuple[str, str | None]])  # who: spot, pose; record: spot, side
    light_only: bool = False  # being out at a light never keeps it for later (ruling 1216)
    leaves_out: tuple[tuple[PersonId, Condition], ...] = ()  # those of `who` who aren't there while it holds (design/scenes/waiting.py `left_out`, ruling 1209)


class Slot(Enum):
    """Where a line plays that belongs to no record."""

    GOAL = "goal"
    CHATTER = "chatter"
    NAG = "nag"
    JOURNAL = "journal"
    SCREEN = "screen"
    RAID = "raid"
    RETURN = "return"


class HomePart(Enum):
    """The parts of the coming-home scene (SC54), in the order they are shown."""

    OPENER = "opener"
    FINISHED = "finished"
    WAITING = "waiting"
    LOST = "lost"


HOME_SEQ = {HomePart.OPENER: Fraction(1), HomePart.FINISHED: Fraction(2), HomePart.WAITING: Fraction(3)}
"""The `seq` of each part that the sheets write. They write none that is LOST."""


@dataclass(frozen=True)
class Blank:
    """How one `{blank}` is filled. The sheets' example isn't compiled, so it can't reach a player (EN73)."""

    sum: Cases[SumId]
    style: str
    """The sheets' `as`: words, noun, fraction and so on."""
    zero: str = ""
    """"none" where no noun follows the blank, so a zero in words is not "no"."""
    never: str = ""
    """The words in place of the number where the store it counts isn't going down."""
    people: tuple[tuple[PersonId, Condition], ...] = ()
    """For a fill that counts people, in place of `sum`: each with what must hold for them to be one of those there. Whoever is
    out on a job isn't counted."""


@dataclass(frozen=True)
class Line:
    id: LineKey
    stretch: StretchId
    where: Slot | str
    """A slot, or the sheets' `in` for a line that belongs to a record."""
    seq: Fraction
    who: str
    when: Condition
    text: str
    blanks: Mapping[str, Blank]
    sets: Sets
    silent: bool = False
    tap: Tap | None = None
    struck: bool = False
    hush: Condition = ALWAYS
    """That no `hushes` state holds (EN12), for daily talk and a return but for what is waiting. Apart from `when`, which
    reads nothing of a later stretch."""
    after_scene: bool = False
    """Of a card's stage or outcome: it plays after the scenes that stage brought, and by itself if none of them plays (EN22)."""
    leads: Lead | None = None
    """Where a goal or a waiting line of the coming home leads (SC2); None: nowhere."""
    mark: LineMark | None = None
    """A journal line's alone."""


@dataclass(frozen=True)
class Answer:
    id: AnswerId
    card: tuple[LineKey, ...]
    when: Condition
    greys: Cases[LineKey]
    """Why it can't be picked. With none that holds, it isn't on screen at all (EN32)."""
    cost: Cases[tuple[Effect, ...]]
    """Paid once. A cost in hours is an effect on HOURS or SHARE, and greys nothing."""
    gives: tuple[Move, ...]
    sets: Sets
    refuses: bool = False
    """The sheets' `counts: no`, or an id of `no`."""
    claimed_by: EffectId | None = None
    """The rate that takes `cost`, which is then shown and not charged."""
    queues: tuple[CardId, ...] = ()
    """They go to the front of the player's queue as it is given, in this order (ruling 519). After the opening, a card whose party nobody has to pick (SC81)."""


@dataclass(frozen=True)
class Left:
    sets: Sets
    soon: bool
    cost: Cases[tuple[Effect, ...]]
    gives: tuple[Move, ...]


@dataclass(frozen=True)
class Question:
    id: OfferId
    stretch: StretchId
    when: Condition
    who: tuple[PersonId, ...]
    place: PlaceId
    told: LineKey | None
    """What follows from answering. None: a question of the opening, which says nothing beside its own words."""
    answers: tuple[Answer, ...]
    left: Left | None
    holds: LineKey | None
    changes: tuple[Answer, ...]
    until: Condition
    """While it holds, an answer can be changed to one of `changes`."""
    again: Condition | None
    pick: bool = False
    on: Changed | None = None


@dataclass(frozen=True)
class Close:
    """What a stretch shuts of the ones before it. The compile has already joined it to each record named (EN34)."""

    when: Condition
    questions: tuple[OfferId, ...]
    cards: tuple[CardId, ...]
    talk: tuple[StretchId, ...]


@dataclass(frozen=True)
class Stretch:
    id: StretchId
    order: int
    """Its place in the story. What makes one record's `stretch` earlier than another's."""
    act: int
    opens: Condition
    """Tested until it first holds. After that the save answers `Fact.OPENED` for the stretch, whatever `opens` comes to."""
    ends: Condition
    """As `opens`: once it has held, the stretch has ended for good."""
    closes: tuple[Close, ...] = ()
    drops_waiting: bool = False
    """As it opens, the scenes that wait are dropped for good."""
    second_day: Condition | None = None
    """On a stretch that is handed over: from when what is said in it is of Day 2. All before it is of Day 1 (ruling 449)."""
    light: Cases[str] = ()
    """On a stretch that is handed over: how the town is lit until it ends, whatever the hour (ruling 547a)."""


@dataclass(frozen=True)
class PieceTarget:
    """One record of scene.jsonl."""

    piece: str


type Company = PersonTarget | PieceTarget | CardTarget
"""Whom or what somebody, or a scene record, is drawn next to."""


@dataclass(frozen=True)
class Screen:
    """A record the page alone uses, passed through: scene, people, screen, spots, pictures, pieces, words, pages. `fields` is
    what the page reads once `when` holds."""

    kind: str
    id: str
    when: Condition
    fields: Mapping[str, object]
    stretch: StretchId = StretchId("")
    """"" for a file that serves them all."""
    goes_with: Mapping[str, Company] = field(default_factory=dict[str, Company])
    """The sheets' `with`, beside a spot of `follows`: by side, `day` or `night`, and "" for a scene record's one spot."""
    idle: Mapping[str, str] = field(default_factory=dict[str, str])
    """The spot for a spot of `work` while no running card has one, by side."""
    instead: Cases[str] = ()
    """On a spot: where people who would be at it go. The new spot's own is read too, and things stay where they are."""
