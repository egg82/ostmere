"""Every rate, pay, cost and gift as one kind of effect (EN3): who it reaches is worked out by the compile step, and a word
nobody has mapped to a target fails the compile."""
from dataclasses import dataclass
from enum import Enum
from fractions import Fraction

from ..engine.core.ids import CardId, OfferId, SkillId, StoreId
from .conditions import ALWAYS, Condition
from .ids import BeatId, BillId, ConsumerId, CrewId, EffectId, PersonId, PlaceId, StateId
from .parts.after import After
from .parts.cart_load import CartLoad
from .parts.kept import Holder, Laid
from .parts.walkers import Floor, Walkers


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
    FLOOR = "floor"
    """The least a store is drawn down to."""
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
    HAND_HOUR = "hand_hour"
    """What each hand-hour makes on the one card that `each` names, a card that ends and is worked by the hour."""
    DAY = "day"
    NIGHT = "night"
    WEEK = "week"
    SEASON = "season"
    VISIT = "visit"
    EACH = "each"
    USED = "used"
    """For each one of what `each` names as it is used, made, moved or turned into something else, as that happens, and never
    times how many there are now, though `each` names a store or a state. It is also what is true of each one by itself, such
    as how long a warm stone lasts."""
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
    economy/loop.py or the story raises. `game:up` happens once each time `of` goes up, for each step it goes."""

    name: str
    of: StateId | None = None
    """The state whose change it is, for a question, a setting changed over or a state going up."""


COMES_TO_HOLD = Event("game:comes_to_hold")
"""Each time the rate's own `when` comes to hold."""


type Who = PersonTarget | CrewTarget | StateTarget
"""People a card names. A state is whoever its value names, and nobody while it has none."""


class Bound(Enum):
    ROOM = "room"
    STOCK = "stock"


@dataclass(frozen=True)
class Measured:
    """The sheets' `game`: a number, or a group of things, that the economy works out. `name` must be one economy/measures.py has."""

    name: str


type Amount = Fraction | Measured
"""Exact, read from the sheet's text and never through a float: 0.1 is 1/10, and the string "2/3" is two thirds (EN128)."""


@dataclass(frozen=True)
class Instead:
    """While `when` holds, the effect reaches these in place of `reaches`, so never both."""

    when: Condition
    reaches: tuple[Target, ...]


@dataclass(frozen=True)
class Cause:
    """A word of the page's own for what changes a store, of the kind `cause` in ui-words."""

    word: str


type ShownAs = CardTarget | PersonTarget | Cause


class Meant(Enum):
    """Which time, or which speed, a rate is about when that isn't a trip's own hours or how fast the work goes."""

    BETWEEN = "between"
    FLATS_AGAIN = "flats_again"
    LATE = "late"
    LEARNING = "learning"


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
    """What `scope` comes to: only what is `reaches` and also one of these. Empty is the whole town, or a scope that was a condition and
    is joined to `when`. An Event here is the next one only. With RAIDS in `each`, a place here means only a raid that lands on it."""
    when: Condition = ALWAYS
    takes_over: tuple[EffectId, ...] = ()
    """These don't act while this one's `when` holds (EN5)."""
    cuts: tuple[EffectId, ...] = ()
    """On a need's `times`: the rates it multiplies, needs or takes from a store, and nothing else."""
    each: tuple[Target, ...] = ()
    """What `for` counts, any of them, never empty for EACH unless SHOWN. With another `per` it multiplies. An EACH with no `for` counts what it reaches. For EACH, a card, scene, Event or RAIDS fires it each time that
    happens. Anything else multiplies it by how many there are now."""
    days: int | None = None
    """It stops for good after this many days of holding."""
    upto: Bound | Fraction | None = None
    sized_hh: Fraction | None = None
    """On TOP: the hand-hours it takes to climb there, which sets how fast experience comes."""
    same_pace: bool = False
    """On TOP: its levels make no work faster."""
    cart_days: Fraction | None = None
    """The fleet's cart-days that this need ties up."""
    unit: str | None = None
    """What `amount` counts where that isn't one of the thing: percent, fraction, hand_hours, days. On a need whose `reaches` isn't a store, a store's name here is what it takes."""
    skips: tuple[EffectId, ...] = ()
    """Effects this one leaves alone though `reaches` has them (EN127)."""
    walkers: Walkers | None = None
    floor: Floor | None = None
    instead: Instead | None = None
    stages: tuple[int, ...] = ()
    """On a card's TIME: only these stages change, and `amount` is shared out evenly over them (EN138)."""
    at_end: bool = False
    """A rate per `each` that waits for the whole card: it isn't `for` a load of it (841)."""
    change: StateId | None = None
    """On a wait: `amount` is the wait of this state's change alone. Every other change of its kind waits as it did."""
    as_they_leave: bool = False
    """What a party takes along comes out of the store as it leaves, as far as there is any, and keeps nobody at home. Without this it is counted as the card ends."""
    held_in: Holder | None = None
    """The sheets' `in`, on a CAP."""
    meant: Meant | None = None
    """The sheets' `in`, on a TIME or a SPEED."""
    hurt: Laid | None = None
    clears: StateId | None = None
    """The state it ends when its days are over."""
    head_start: int | None = None
    """On LEARNING: the most hand-hours it holds."""
    every: int = 1
    """With DAY: it acts at every so many dawns, all of `amount` at once."""
    out_of: StoreId | None = None
    """The sheets' `from`: the store that `amount` comes out of."""
    instead_of: tuple[StoreId, ...] = ()
    """On a need: the stores it spares. Its own store is taken first, up to `amount` and one for one (EN111)."""
    pool: EffectId | None = None
    """The rate that says how much this one can move in all."""
    no_cap: bool = False
    """The store this rate opens has no cap, and so is never full."""
    past_floor: bool = False
    """Fired, it takes what is in the store, whatever the floor."""
    after: After | None = None
    load: CartLoad | None = None
    draws: bool = False
    """It takes what comes into its store as it comes, until it has had its amount, and leaves alone what was there."""
    person: PersonId | None = None
    """It acts only on a trip that this person is on."""
    leaves: Fraction | None = None
    """On a card's pay out of a pool: what it always leaves in it (EN112)."""
    goes_out_with: EffectId | None = None
    """Where an empty store shuts what burns, this goes out beside that one (StateDef.goes_out)."""
    shown_as: ShownAs | None = None
    """The name of its row where a store's rate is opened up. Rates of one store with the same name are one row, with their sum."""
    out_as: str | None = None
    """The id of its words in the list of what is out."""
    claim_as: str | None = None
    """The id of its words on the day bar, where it takes some of somebody's day."""
    but: tuple[PersonId, ...] = ()
    """Whoever it leaves out, where `of` is a word for several people."""
    cards: tuple[CardId, ...] = ()
    """Whose hurts count, for what comes with a fresh hurt."""
    in_place_of: StateId | None = None
    """For each walk: the state that says whose place the player takes."""
    first_waits_for: OfferId | None = None
    """For each fresh hurt: the question that the first in the game waits for. Its answer is the state of the same name."""
