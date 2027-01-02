"""What a view says of a card, a road and somebody's day beyond their figures."""
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum

from ..design.cards import ByCrew, ByParty, Card
from ..design.conditions import Facts
from ..design.ids import OPENING, PlaceId, StateId
from ..economy.cardlife import same_stay, theirs
from ..economy.cards import Wait, state_of, waits
from ..economy.loads.lying import by_load
from ..economy.placing.party_waits import goes_again_with, lacking, ordered, waits_home
from ..economy.stages import only_takes, own_days, runs_by_tap, takes_hands, taps
from ..economy.state import CardShare as CardShare
from ..economy.state import Mix as Mix
from ..economy.state import Queued, Until
from ..economy.state import NeedIs as NeedIs, Otherwise as Otherwise
from ..economy.state import RuleKind as RuleKind
from ..economy.state import SeasonIs as SeasonIs
from ..economy.stores import Town
from ..economy.state import AmountMark as AmountMark, Mark as Mark, OnStore as OnStore, ShareMark as ShareMark
from ..engine.core.ids import CardId, SkillId, StoreId
from .actions import Refusal
from .views.days import ClaimView as ClaimView, DayKind as DayKind, DayView as DayView, Progress


class CardGroup(Enum):
    """The work page's three (SC22), and what stands beside them."""

    CHANGED = "changed"
    UNDER_WAY = "under_way"
    COULD_START = "could_start"
    EVERY_DAY = "every_day"
    """In the block of the everyday jobs, after the others (`show/everyday.py`)."""
    GOAL = "goal"
    """By the goal's own work, ahead of the others (`on_tasks`)."""


class CardChange(Enum):
    FIRST_SHOWN = "first_shown"
    NEW_STAGE = "new_stage"
    NEED_MET = "need_met"
    PRICE = "price"


class Matters(Enum):
    """Which one number a closed card shows (SC23)."""

    TIME_LEFT = "time_left"
    SHORT = "short"
    PRICE = "price"
    NEED = "need"
    """An unmet need of the next stage, in the card's `unmet_need`."""
    COUNT = "count"
    NOTHING = "nothing"


class CardTap(Enum):
    """What sending a card with nobody named does now."""

    START = "start"
    STOP = "stop"
    """Its people come off it after this trip (EN38)."""


class JobOrder(Enum):
    """Where the player's order of a job stands that they have no hand in, or of a party that can't leave before they are home."""

    OPEN = "open"
    """It can be ordered."""
    PICK = "pick"
    """So can this one, once the player has picked who goes: a party that waits for them to come home (1130)."""
    STANDS = "stands"
    """It is ordered, and waits for its stores or for who goes."""


class Queueing(Enum):
    """What the queue takes a card as. A rule that taps takes either."""

    TAP = "tap"
    """It has a bar of its own, that the player can tap."""
    RUN = "run"
    """A line of the mix."""
    LOAD = "load"
    """Background work, laid a load at a time. The queue takes it as a tap, and needs no hands for it."""


def queues_as(card: Card, facts: Facts) -> Queueing | None:
    """For the view and for the refusals alike. None: neither. After the opening, only what a tap gives the player's hands or their whole day,
    and what takes something and no hands at all (1101)."""
    if not isinstance(card.doer, ByCrew):
        return None
    if by_load(card):
        return Queueing.LOAD
    if card.standing is not None:
        return Queueing.RUN if card.stretch == OPENING or runs_by_tap(card) else None
    tapped = taps(card, facts) if card.stretch == OPENING else takes_hands(card, facts) or bool(own_days(card, facts)) or only_takes(card, facts)
    return Queueing.TAP if tapped else None


def _by_order(town: Town, card: Card) -> bool:
    """Of what a tap starts, the jobs that take none of the player's time and that Next doesn't take: somebody else's, or nobody's (1125)."""
    return (isinstance(card.doer, ByCrew) and card.standing is None and taps(card, town.facts) and queues_as(card, town.facts) is None
            and state_of(town.economy, card.id).stage == 0)


def _party_order(town: Town, card: Card) -> JobOrder | None:
    state = state_of(town.economy, card.id)
    if state.next_party is None or not lacking(town, card):
        return None
    if ordered(town, card):
        return JobOrder.STANDS
    if not waits_home(town, card) or same_stay.takes_one_more(town, card):
        return None
    return JobOrder.OPEN if goes_again_with(town, card) else JobOrder.PICK


def order_of(town: Town, card: Card) -> JobOrder | None:
    """None too once anything of it has begun."""
    if isinstance(card.doer, ByParty):
        return _party_order(town, card)
    if not _by_order(town, card):
        return None
    if state_of(town.economy, card.id).tapped:
        return JobOrder.STANDS if Wait.PILE in waits(town, card) else None
    return JobOrder.OPEN if theirs.waits_for_player(town, card) else None


@dataclass(frozen=True)
class StageView:
    """`waits` is words that are already on the card, for the stage that is next (SC25)."""

    stage: int
    done: bool
    takes: tuple[tuple[StoreId, int], ...]
    waits: tuple[str, ...]


@dataclass(frozen=True)
class SettingView:
    """One setting, on its place's row where a card has one for each place (SC30)."""

    state: StateId
    place: PlaceId | None
    now: str
    """The id of the option in force."""
    options: tuple[tuple[str, str, str | None], ...]
    """Each value written as text, its name, and what it changes, in words. None: the sheets don't say."""
    counts_from: str | None


@dataclass(frozen=True)
class GuardView:
    """Something that guards a road (SC35)."""

    guard: StateId
    on: bool
    cost: tuple[tuple[StoreId, int], ...] | None
    """None once the screen leaves costs out."""
    hours: int = 0
    """Hand-seconds, for a price in hours."""


@dataclass(frozen=True)
class QueueRow:
    """One entry of the queue. Its names are sent whether or not they are on screen."""

    entry: Queued
    work: int = 0
    """The whole of a run or of an answer's hours, in hand-seconds."""
    left_s: int | None = None
    """Of a run, what is left of the round under way, or what one would take, in seconds, less what is spared as the need it meets is over sooner
    (show/head/over.py, `run_left`). None while the player can't work. Of a job laid a load at a time, the same of its loads (show/tasks/loaded.py, `load_left`)."""
    lacks: tuple[tuple[StoreId, int | None, int], ...] = ()
    """Each store that it is short of: what there is towards it and what it needs, as its card has them."""
    laid: Mapping[StoreId, int] = field(default_factory=dict[StoreId, int])
    """What of that lies in the job's pile."""
    kept: tuple[tuple[StoreId, CardId], ...] = ()
    """Where nothing else keeps it back: each store that entries above it need, with the first such job (SC23)."""
    held: Refusal | None = None
    """A flag keeps it back (`held_off`)."""
    all_day: bool = False
    """It is under way with the player's whole day (EN105)."""
    ready: bool = False
    """A trip of the player's own that has all it takes, and waits for their press (SC81)."""
    after: CardId | None = None
    """The rule's job that it waits for in the place before the rules (914). None too for one there while no rule's job would run, and during a step of an answer's hours."""
    waits: bool = False
    """A mix that nothing in it can run now (991)."""
    job: CardId | None = None
    """The job of such a mix whose reason its row gives: the first."""
    name: str = ""
    """The button of the answer whose hours it is (SC81)."""
    done: int = 0
    """What is done of those, in hand-seconds."""
    bar: Progress | None = None
    """Of those hours."""
    steps: int = 0
    """How many they are worked in."""
    ends: int | None = None
    """When the step under way ends."""
    stay: tuple[int, int] | None = None  # of a second job in one stay over there (EN92): when it starts, and when the player is home after it


@dataclass(frozen=True)
class QueueView:
    rows: tuple[QueueRow, ...] = ()
    on: int | None = None
    """The place in `rows` of the entry that the hands are on."""
    can: bool = False  # an entry can start now
    next: int | None = None  # the row of an answer's with a step before the rules' next round, while something else has the hands
    before: int | None = None  # the row that can have the hands while rules are under Next, which they wait for


class ScreenKind(Enum):
    WORK = "work"
    TOWN = "town"
    MAP = "map"
    BOOK = "book"
    MIXES = "mixes"
    RULES = "rules"
    STORES = "stores"
    SKILLS = "skills"
    PARTY = "party"
    ROADS = "roads"
    NEEDS = "needs"
    BILL = "bill"
    ORDERS = "orders"


@dataclass(frozen=True)
class ScreenView:
    """A tab, page or board whose record has opened it (SC3)."""

    screen: ScreenKind
    new: bool
    """Not opened by the player yet."""

WORK = "hours"
"""The sheets' id for an hour of work, beside the stores in a cost."""
TURNED_AWAY = "raid_turned"
"""The word for a raid that something turns away."""
REST = "rate_rest"
"""The name of the last row under a store's rate: what no other row there names (508)."""


class Named(Enum):
    """What an id in View.names is an id of. Two kinds can use one id."""

    STORE = "store"
    ONE_OF = "one_of"
    SEASON = "season"
    FELT = "felt"
    """The state of a need of the player's own."""
    CARD = "card"
    PERSON = "person"
    CREW = "crew"
    TOWN_MIX = "town_mix"
    PLACE = "place"
    SKILL = "skill"
    MIX = "mix"
    OUTCOME = "outcome"
    SETTING = "setting"
    GUARD = "guard"
    RAID_WHERE = "raid_where"
    RAID_GUARD = "raid_guard"
    RAID_STATE = "raid_state"
    BILL = "bill"
    CONSUMER = "consumer"
    CHAIN = "chain"
    SOURCE = "source"
    """An effect or card on a rate, or a claim on a day."""
    KEEPS = "keeps"
    """A job or state that keeps somebody, as the reason in words."""
    NEED = "need"
    """A card, as what it waits for in words."""


@dataclass(frozen=True)
class GoalView:
    """What a mix in the queue could be ended by."""

    until: Until
    name: str
    """Of its store or skill."""
    lands_at: int


@dataclass(frozen=True)
class SkillAheadView:
    """When a skill's next level comes under the player's mix, as it stands and as edited."""

    skill: SkillId
    name: str
    level: int
    """The next one."""
    now_at: int | None
    """By the rates the mix begins with. None: it never comes."""
    then_at: int | None
    """By the look at the copy (SC40). None: nothing of it moved in that look."""
