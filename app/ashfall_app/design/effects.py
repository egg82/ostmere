"""Every rate, pay, cost and gift as one kind of effect (EN3): who it reaches is worked out by the compile step, and a word
nobody has mapped to a target fails the compile."""
from dataclasses import dataclass
from enum import Enum
from fractions import Fraction

from ..engine.core.ids import CardId, OfferId, SkillId, StoreId
from .conditions import ALWAYS, Condition
from .ids import BeatId, CrewId, EffectId, PersonId, PlaceId, StateId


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
    CROSSING = "crossing"


type Target = StoreTarget | CardTarget | PersonTarget | CrewTarget | SkillTarget | PlaceTarget | Flow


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


@dataclass(frozen=True)
class SkillTarget:
    skill: SkillId


@dataclass(frozen=True)
class PlaceTarget:
    place: PlaceId


class Bound(Enum):
    ROOM = "room"
    STOCK = "stock"


@dataclass(frozen=True)
class Measured:
    """The sheets' `game`: the amount is one the economy works out. `name` must be one economy/measures.py has."""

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
    """What `of` and `scope` come to, never empty but for SHOWN. A scope that is itself a condition is joined to `when`."""
    when: Condition = ALWAYS
    takes_over: tuple[EffectId, ...] = ()
    """These don't act while this one's `when` holds (EN5)."""
    each: StateId | StoreId | CardId | BeatId | OfferId | Flow | None = None
    """What EACH counts, None for every other `per`. A state or store multiplies; a card, scene or raid fires it."""
    days: int | None = None
    """It stops for good after this many days of holding."""
    upto: Bound | Fraction | None = None
