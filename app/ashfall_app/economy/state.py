"""The economy's share of a save. Time is whole seconds since the save began and quantities are engine units (engine/core/units.py),
so every number here is an int. Every segment starts at `time`."""
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum

from ..design.conditions import Value
from ..design.ids import BillId, ConsumerId, CrewId, EffectId, OutcomeId, PersonId, PlaceId, StateId
from ..engine.core.ids import CardId, SkillId, StoreId
from ..engine.core.segments import Segment
from ..engine.core.state import Pause
from .hands.days import (CardShare as CardShare, Day as Day, Mix as Mix, MixRule as MixRule, MixShare as MixShare, OnStore as OnStore, AmountMark as AmountMark, Mark as Mark, ShareMark as ShareMark, NeedIs as NeedIs, Otherwise as Otherwise,
                         Part as Part, Queued as Queued, QueuedMix as QueuedMix, QueuedRun as QueuedRun,
                         QueuedTap as QueuedTap,
                         Rule as Rule, RuleKind as RuleKind, SeasonIs as SeasonIs, SkillAt as SkillAt,
                         StoreAt as StoreAt, StoreShare as StoreShare, TapRule as TapRule, Until as Until, Waits as Waits)


@dataclass(frozen=True)
class Trip:
    """One party out on one job. Settings and hours are read as it leaves and don't change under it."""

    people: tuple[PersonId, ...]
    """Those picked, in the order of the card's `come`. `sent:` and `party:` count these."""
    along: tuple[PersonId, ...]
    left_at: int
    back_at: int
    settings: Mapping[StateId, Value]


@dataclass(frozen=True)
class CardState:
    """Absent from Economy.cards means never touched."""

    stage: int = 0
    pile: Mapping[StoreId, int] = field(default_factory=dict[StoreId, int])
    work: Segment | None = None
    """Thousandths of a hand-second put into the stage under way, None between stages. It starts as the stage does."""
    ends: int | None = None
    """When the stage under way is done, for one that takes time and not hands: a trip, or a day of the player's own."""
    whole_day: bool = False
    """The stage under way has the player's whole share (EN105)."""
    settings: Mapping[StateId, Value] = field(default_factory=dict[StateId, Value])
    """The card's settings as the last stage to start read them."""
    fell: frozenset[StateId] = frozenset()
    """Settings whose value was taken away, until the player changes them (EN39)."""
    tapped: bool = False
    """The player has started a card that waits for it, and every stage of it goes on from that."""
    owed: bool = False
    """It has finished, and what fires with that waits until the story has applied its marks."""
    harmed: bool = False
    """What came of that finish hurt somebody. It is over once what fires with it has."""
    trip: Trip | None = None
    last_trip: Trip | None = None
    """What the card's own marks read, and `sent:` once it is done."""
    paid: Mapping[StoreId, int] = field(default_factory=dict[StoreId, int])
    """What the stage under way took."""
    pays: frozenset[EffectId] | None = None
    """On a card that passes by itself, those of its pays that held as the bar began: it gives by what it took by."""
    given: int = 0
    """Thousandths of a hand-second that the next stage starts with, from one that was open as the card started afresh."""
    before: Mapping[StateId, Value] = field(default_factory=dict[StateId, Value])
    """States as they stood before the last finish's marks, for the rates that fire with it and read them so."""
    due: bool = False
    """It starts afresh once whoever is out on it is done."""
    holding: bool = False
    """The condition its `again` waits for held when last looked at, so only its coming to hold counts."""
    lit: bool = False
    """The visit has come that the card waits for: the first after a night to begin, or any to finish when it is `held`."""
    away_since: int | None = None
    """Since when a mark in progress has been losing work, with nobody at the stone (EN96). The hours the game was closed are left out."""
    away_takes: int = 0
    """Thousandths of a hand-second that each half-day of that takes, as the rates that acted said."""
    chances: tuple[tuple[OutcomeId, int], ...] = ()
    """What could come of it as whoever does it set out, each as a part of their sum. It rolls by these."""
    turns: int = 0
    """Times it has started afresh, so a retry rolls again (EN50)."""
    held: bool = False
    """Its last stage is done and somebody could be hurt by what comes, so it finishes and rolls at a visit (EN51). Whoever is out stays out."""
    first_shown: int | None = None
    """When a visit first had the card on screen: the order of the everyday jobs goes by it."""
    next_party: tuple[PersonId, ...] | None = ()
    """Who goes on the next trip of a card that goes again by itself, until the player changes them (EN89). None: the player has
    stopped an unlimited card, and nobody goes until it is started or somebody is picked (EN38)."""

    @property
    def begun(self) -> bool:
        """A stage is built, one is under way and so paid for, or somebody is out on it."""
        return self.stage > 0 or self.work is not None or self.trip is not None


@dataclass(frozen=True)
class Hurt:
    person: PersonId
    cause: EffectId
    since: int
    bed_until: int
    work_until: int
    work: EffectId | None = None
    """The rate that names what they are kept off once they are up."""
    up: bool = False
    """They are out of bed, which waits for a visit."""
    clears: tuple[StateId, ...] = ()
    """The states that end as its days do."""


class Ill(Enum):
    GUMS = "gums"
    FEVER = "fever"


@dataclass(frozen=True)
class Case:
    """One of the sick (EN120)."""

    kind: Ill
    person: PersonId | None
    """None for a case that is nobody the sheets name."""
    ends: int
    had_liver: bool = False


@dataclass(frozen=True)
class Claim:
    """Hours owed with no card: a first job, an answer's cost, a bill's price (EN139). It is filled before any share."""

    source: EffectId
    who: PersonId | CrewId | None
    """None is the town."""
    work: Segment
    """Thousandths of a hand-second put in."""
    whole: int
    """Hand-seconds it takes."""
    done_at: int | None = None
    """When it was worked off. It is kept after that only while a pay still waits on this."""
    words: str = ""
    """For what an answer takes, its button as the player saw it then. A rate's claim goes by the rate."""


@dataclass(frozen=True)
class Load:
    """Something on the way, or arrived within the last seven days (EN70)."""

    place: PlaceId
    store: StoreId
    amount: int
    sent_at: int
    lands_at: int


class Pick(Enum):
    HAND = "hand"
    RESTED = "rested"
    """Whoever has been home longest since a job."""
    BEST = "best"


class Me(Enum):
    """Whether a rule can pick the player."""

    NEVER = "never"
    DARK = "dark"
    """Not for a job that would start while it is dark."""
    ANY = "any"


@dataclass(frozen=True)
class PartyRule:
    """The player's rule for who fills a job with one place. All of it holds at once (EN44)."""

    who: Pick
    card: CardId | None
    """None for every such job."""
    twice: bool = False
    """Whoever went on the job last time isn't picked for it."""
    me: Me = Me.NEVER


@dataclass(frozen=True)
class Orders:
    """The lists the player puts in order. Each owner is one module: chain, carts, bill, parties, stores."""

    chain: tuple[StateId, ...]
    chain_in_force: tuple[StateId, ...]
    """The copy taken at the last light (EN114)."""
    carts: tuple[PlaceId, ...]
    bill: tuple[BillId, ...]
    parties: tuple[PartyRule, ...]
    splits: Mapping[StoreId, Mapping[ConsumerId, int]]
    """Basis points of a shared store. Absent means equal parts (EN57)."""
    placed: Mapping[StateId, Value] | None = None
    """How the player had set the working's order at the last dawn it stood at, which is the order in force (EN114). None before one."""
    feeds_asked: int = 0
    """The working's feeds as the player had set them when the economy last looked."""
    feeds_paid: int = 0
    """Those paid for since the last dawn (EN113). They run until the next."""
    queue: tuple[Queued, ...] = ()
    """What the player's hands do next, in the opening alone (ruling 463). Only the first acts, after the rules and before the mix."""


GAP = PlaceId("gap")
"""The yard, by the gap in the palisade, in RaidState.untold. "town" there is the closed gate."""


@dataclass(frozen=True)
class RaidState:
    due_part: Mapping[PlaceId, int]
    """Millionths of a raid owed on each road."""
    spent_guards: frozenset[StateId]
    untold: tuple[tuple[PlaceId, StoreId | None, int], ...]
    """Raids nobody has heard of, oldest first: where, what went, how much. Of two stores, the one they went for first. A RaidsTold takes the oldest off."""
    last: int | None = None
    """When the newest of `untold` came, in seconds since the save began. None: not known."""

    @property
    def took(self) -> str | None:
        """Which place on the road the raid to be told next took from. None where it was turned away, or came to the town."""
        place, store, _ = self.untold[0] if self.untold else (None, None, 0)
        if place == GAP:
            return "town"
        return str(place) if store and place != "town" else None


@dataclass(frozen=True)
class Learned:
    """How far the player has come in one skill. The level is worked out (skills/tops.py)."""

    work: Segment = Segment(0, 0, 0)
    """Hand-seconds the player has put in. None are kept past the top."""
    lifts: tuple[EffectId, ...] = ()
    """What has lifted its top, in the order that it did."""
    saved: int = 0
    """Hand-seconds of lessons, for when the next part opens."""
    ahead: int = 0
    """Those of a part that has opened, which are being paid out."""
    old: int = 1
    """The level before any lift: 1, or what the opening left the player with."""
    part: int = 0
    """Of the next hand-second of `work`, in thousandths."""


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


@dataclass(frozen=True)
class Economy:
    time: int
    stores: Mapping[StoreId, Segment]
    skills: Mapping[SkillId, Learned]
    cards: Mapping[CardId, CardState]
    mixes: tuple[Mix, ...]
    days: Mapping[PersonId | CrewId, Day]
    pauses: tuple[Pause, ...]
    hurts: tuple[Hurt, ...]
    cases: tuple[Case, ...]
    claims: tuple[Claim, ...]
    """In the order they are filled, so the last goes short first."""
    placed: Mapping[PersonId, CrewId]
    """Where the player last put somebody: a crew or a town mix."""
    town_mixes: TownMixes
    orders: Orders
    loads: tuple[Load, ...]
    raids: RaidState
    unpaid: frozenset[BillId]
    spent: Mapping[EffectId, int]
    """Seconds used of an effect with `days`, and firings of a ONCE effect. One that is owed each time its `when` comes to hold is here while it holds."""
    tallies: Mapping[str, int]
    """Counts a measure needs and no other field gives, such as hand-hours by person (EN86). Names are measures.py's."""
    dusk: int
    """When it next gets dark, 12 hours before a dawn. Each dawn moves it on a day, so from this instant to that dawn it is night."""
    arcana_from: int | None = None
    """The player's Arcana level as the stretch in economy/arcana.py first opened (EN84). None before."""
    parted: frozenset[StoreId] = frozenset()
    """Stores that cards still get only their part of though they are no longer empty, or no longer full: up to an hour's worth from there,
    or until they stop moving away from it (answer 359)."""
    last_work: SkillId | None = None
    """The skill of the last card the player's own hands worked on (EN155)."""
    worths: Mapping[StoreId, Segment] = field(default_factory=dict[StoreId, Segment])
    """What a load of a store was worth as it was last paid (limits/runs.py). One with none is worth its whole."""


@dataclass(frozen=True)
class Finished:
    """A card's stage, handed to the story to apply. The roll is already made."""

    card: CardId
    stage: int
    at: int
    last: bool
    trip: Trip | None
    outcome: OutcomeId | None
    settings: Mapping[StateId, Value] = field(default_factory=dict[StateId, Value])
    """As the stage read them when it started. Marks read these and `trip`, through economy/cards.py's `went`."""
    brought: Mapping[StoreId, int] = field(default_factory=dict[StoreId, int])
    """What the card's `brings` came to. The economy has already put it in the stores."""
    pays: frozenset[EffectId] | None = None
    """The pays that were settled as the stage started. None: each is judged now, after the marks."""
