"""Every rate, pay, cost and gift as one kind of effect (EN3): who it reaches is worked out by the compile step, and a word
nobody has mapped to a target fails the compile."""
from dataclasses import dataclass
from enum import Enum
from fractions import Fraction

from ..engine.core.ids import CardId, SkillId, StoreId
from .conditions import ALWAYS, Condition
from .ids import BeatId, BillId, ConsumerId, CrewId, EffectId, PersonId, PlaceId, StateId


class On(Enum):
    """The `on` words of acts-vocabulary.jsonl that act. `said` compiles to no effect: something else does the work."""

    STORE = "store"
    CAP = "cap"
    HOURS = "hours"
    SHARE = "share"
    NEED = "need"
    LESSER_NEED = "lesser_need"
    YIELD = "yield"
    SPEED = "speed"
    TIME = "time"
    ODDS = "odds"
    RAIDS = "raids"
    MARK = "mark"
    SPLIT = "split"
    TOP = "top"
    WORTH = "worth"
    SHOWN = "shown"
    """Only printed. Kept because a line's sum may read its amount."""


class Do(Enum):
    ADD = "add"
    TAKE = "take"
    TIMES = "times"
    DIVIDE = "divide"
    SET = "set"


class Per(Enum):
    HOUR = "hour"
    DAY = "day"
    NIGHT = "night"
    WEEK = "week"
    SEASON = "season"
    VISIT = "visit"
    EACH = "each"
    ONCE = "once"
    STANDING = "standing"
    """The sheets' null: it changes a figure for as long as it holds, and nothing falls due."""


class Flow(Enum):
    """Things an effect can reach that no record has an id for."""

    TOWN = "town"
    RAIDS = "raids"
    LONE_WOLVES = "lone_wolves"
    """Their part of the raids, added up by itself and never below none before it joins RAIDS."""
    CROSSING = "crossing"


type Target = (StoreTarget | CardTarget | PersonTarget | CrewTarget | SkillTarget | PlaceTarget | StateTarget | SceneTarget
               | BillTarget | ConsumerTarget | Event | Measured | Flow)
"""Everything a sheet's word can stand for: the one closed set for an effect's `of`, `scope` and `for` and a crew's `per`. A
tag is its cards, a group of people each of them, and a season or any other condition joins the `when` instead."""


@dataclass(frozen=True)
class StoreTarget:
    store: StoreId


@dataclass(frozen=True)
class CardTarget:
    """One card, or one item of it: what it makes, or an input."""

    card: CardId
    item: StoreId | None = None


@dataclass(frozen=True)
class PersonTarget:
    person: PersonId


@dataclass(frozen=True)
class CrewTarget:
    crew: CrewId


class Top(Enum):
    OLD = "old"
    SECOND = "second"
    STORY = "story"


@dataclass(frozen=True)
class SkillTarget:
    skill: SkillId
    top: Top | None = None
    """Which top a TOP effect lifts, None for every other effect."""


@dataclass(frozen=True)
class PlaceTarget:
    place: PlaceId
    """A page's place, or `game:<name>` for one that only the economy knows, such as the line."""


@dataclass(frozen=True)
class StateTarget:
    """A state: its count, or whoever or whatever its value names."""

    state: StateId


@dataclass(frozen=True)
class SceneTarget:
    beat: BeatId


@dataclass(frozen=True)
class BillTarget:
    line: BillId


@dataclass(frozen=True)
class ConsumerTarget:
    consumer: ConsumerId


@dataclass(frozen=True)
class Event:
    """Something that happens and has no record of its own: a hurt, a cart's trip, an answer. `name` must be one that
    economy/loop.py or the story raises."""

    name: str
    of: StateId | None = None
    """The state whose change it is, for a question or a setting changed over."""


type Who = PersonTarget | CrewTarget | StateTarget
"""People a card names. A state is whoever its value names, and nobody while it has none."""


class Bound(Enum):
    ROOM = "room"
    STOCK = "stock"


@dataclass(frozen=True)
class Measured:
    """The sheets' `game`: a number, or a group of things, that the economy works out. `name` must be one economy/measures.py
    has."""

    name: str


type Amount = Fraction | Measured
"""Exact, read from the sheet's text and never through a float: 0.1 is 1/10, and the string "2/3" is two thirds (EN128)."""


@dataclass(frozen=True)
class Effect:
    id: EffectId
    on: On
    of: str
    """The sheets' word, for reports and for the list that explains a rate. Nothing decides by it: `reaches` does."""
    op: Do
    amount: Amount
    per: Per
    scope: str | None
    """As `of`: the sheets' word. None is the whole town."""
    reaches: tuple[Target, ...]
    """What `of` comes to, any of them, never empty but for SHOWN."""
    within: tuple[Target, ...] = ()
    """What `scope` comes to: only what is `reaches` and also one of these. Empty is the whole town, or a scope that was a
    condition and is joined to `when`. An Event here is the next one only."""
    when: Condition = ALWAYS
    takes_over: tuple[EffectId, ...] = ()
    """These don't act while this one's `when` holds (EN5)."""
    each: tuple[Target, ...] = ()
    """What `for` counts, any of them, never empty for EACH unless SHOWN. With another `per` it multiplies. An EACH with no `for` counts what it reaches. For EACH, a card, scene, Event or RAIDS fires it each time that
    happens. Anything else multiplies it by how many there are now."""
    days: int | None = None
    """It stops for good after this many days of holding."""
    upto: Bound | Fraction | None = None
    sized_hh: Fraction | None = None
    """On TOP: the hand-hours it takes to climb there, which sets how fast experience comes."""
    cart_days: Fraction | None = None
    """The fleet's cart-days that this need ties up."""
    unit: str | None = None
    """What `amount` counts where that isn't one of the thing: percent, fraction, hand_hours, days. On a need whose `reaches` isn't
    a store, a store's name here is what it takes."""
    skips: tuple[EffectId, ...] = ()
    """Effects this one leaves alone though `reaches` has them (EN127)."""
