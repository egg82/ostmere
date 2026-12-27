"""What a view says of a card, a road and somebody's day beyond their figures."""
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum

from ..design.cards import ByCrew, Card
from ..design.conditions import Facts
from ..design.ids import OPENING, EffectId, PersonId, PlaceId, StateId
from ..economy.loads.lying import by_load
from ..economy.stages import own_days, runs_by_tap, takes_hands, taps
from ..economy.state import CardShare as CardShare
from ..economy.state import Mix as Mix
from ..economy.state import Queued, Rule, Until
from ..economy.state import NeedIs as NeedIs
from ..economy.state import Otherwise as Otherwise
from ..economy.state import RuleKind as RuleKind
from ..economy.state import SeasonIs as SeasonIs
from ..economy.state import AmountMark as AmountMark, Mark as Mark, OnStore as OnStore, ShareMark as ShareMark
from ..engine.core.ids import CardId, MixId, SkillId, StoreId
from .actions import Refusal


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


class Queueing(Enum):
    """What the queue takes a card as. A rule that taps takes either."""

    TAP = "tap"
    """It has a bar of its own, that the player can tap."""
    RUN = "run"
    """A line of the mix."""
    LOAD = "load"
    """Background work, laid a load at a time. A rule takes it, and the queue doesn't."""


def queues_as(card: Card, facts: Facts) -> Queueing | None:
    """For the view and for the refusals alike. None: neither. After the opening, only what a tap gives the player's hands or their whole day."""
    if not isinstance(card.doer, ByCrew):
        return None
    if by_load(card):
        return Queueing.LOAD
    if card.standing is not None:
        return Queueing.RUN if card.stretch == OPENING or runs_by_tap(card) else None
    tapped = taps(card, facts) if card.stretch == OPENING else takes_hands(card, facts) or bool(own_days(card, facts))
    return Queueing.TAP if tapped else None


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
class ClaimView:
    source: EffectId | CardId
    share_bp: int
    fails: bool


@dataclass(frozen=True)
class DayView:
    """The day of one person or crew that has a row (SC41, SC43)."""

    who: str
    crew: bool
    active: MixId | None
    """The player's choice."""
    running: MixId | None
    """What runs now: a rule's mix over it, or the same."""
    rules: tuple[Rule, ...]
    passed: tuple[int, ...]
    """The positions in `rules` of those that hold and are passed over, because their mix can't run."""
    on: int | None
    """The position in `rules` of the one that sets what runs now, None where none does."""
    holding: tuple[int, ...]
    """The positions in `rules` of those that hold now, whatever they run."""
    full: tuple[tuple[CardId, StoreId, int], ...]
    """Cards whose store is full, and what each wastes, in engine units a second."""
    doing: str | None
    """While the pot is dry, what the row says in place of what they usually do (EN56)."""
    job: CardId | None
    """The card that has their hands before their mix does: of the player, one that a tap, a rule or the queue put them on; of anybody
    else, a job they are out on, or one that ends and has every hour of their day (781)."""
    and_waits: tuple[int, ...] = ()
    """The positions in `rules` of those that wait for the second of their two things alone."""
    may_add: tuple[CardId, ...] = ()
    """The crews' jobs that are theirs to take into a mix: for a crew, its own; for anybody else, those of the player's crew, on top
    of every job that no crew has (CardView.crews_job). With either, the jobs that name the row's person and nobody else."""
    person: PersonId | None = None
    """On a crew of one named person: whose day it is."""
    job_parts: tuple[tuple[CardId, int], ...] = ()
    """Of anybody but the player: the lines of their day that aren't their mix's, each with its part in basis points (807, 811): jobs,
    and the work of a crew of several that they are in. None of them comes before the mix."""
    claims: tuple[ClaimView, ...] = ()
    """Of anybody but the player: the claims beside `job` or `job_parts`, each with its own part and not a sum of those before (810)."""
    crew_has: str | None = None
    """The crew of several whose work has them, while their own mix gets no hours: the mix is then nowhere said to be on (811)."""
    mix_has: int | None = None
    """Of anybody but the player: what the mix that is on has of their day, in basis points (814). None: all of it, or no mix."""
    job_has: int | None = None
    """Of anybody but the player: what `job` has of the day beside claims, in basis points (814). None: no job, or no claims."""
    line_waits: tuple[tuple[CardId, Refusal], ...] = ()
    """Of a crew of several: its lines that a store holds, each with what it is short of (823)."""
    jobs_over: tuple[int, ...] = ()
    """The positions in `rules` of those whose job is over for good."""
    idle: bool = False
    """Nothing in the mix that the player set can run (SC72): of a crew of several, for everybody in it."""


@dataclass(frozen=True)
class QueueRow:
    """One entry of the queue. Its names are sent whether or not they are on screen."""

    entry: Queued
    work: int = 0
    """The whole of a run, in hand-seconds."""
    left_s: int | None = None
    """Of a run, what its rounds still to be done would take, in seconds. None while the player can't work."""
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
    after: CardId | None = None
    """The rule's job that it waits for in the place before the rules (914). None too for one there while no rule's job would run."""


@dataclass(frozen=True)
class QueueView:
    rows: tuple[QueueRow, ...] = ()
    on: int | None = None
    """The place in `rows` of the entry that the hands are on."""
    can: bool = False
    """An entry can start now."""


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
