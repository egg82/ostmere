"""What the player is asked and what there is to do: each question with its answers, and each card with who could go on it."""
from collections.abc import Mapping
from dataclasses import dataclass, field

from ...design.conditions import Value
from ...design.ids import PersonId, PlaceId, StateId
from ...economy.cardlife.standing import Unfilled
from ...economy.steps import Odds
from ...engine.core.ids import AnswerId, CardId, OfferId, StoreId
from ...engine.core.segments import Segment
from ..actions import Refusal
from ..told import Beside, HurtView, Link
from ..work import CardChange, CardGroup, CardTap, JobOrder, Matters, Named, Queueing, SettingView, StageView
from .days import Progress


@dataclass(frozen=True)
class Asked:
    """One need as its two halves, so that the page can set the number off."""

    asked: str
    have: int | None
    """What there is towards it. None: a clock, which counts nothing."""


@dataclass(frozen=True)
class StartsView:
    cost: tuple[tuple[StoreId, int, int], ...]
    """What one stage takes, each with what the player has."""
    stages_left: int | None
    """None: it has no last one."""


@dataclass(frozen=True)
class AnswerView:
    answer: AnswerId
    lines: tuple[str, ...]
    refusal: Refusal | None
    cost: tuple[tuple[StoreId, int, int], ...]
    """Each with what it costs and what the player has (SC17)."""
    hours: int
    """Hand-seconds of the player's or the town's that it costs."""
    sections: tuple[tuple[str | None, str], ...]
    """The text after the button's label, cut at its headings (SC21). One with no heading for a plain answer."""
    stands: bool
    """How things stand now, for a question that can be changed or is asked again."""
    picks: bool = False
    """It picks a job, which goes to the top of Next (SC81)."""
    hours_next: bool = False
    """It leaves hours that the player owes, which go to the top of Next (SC81)."""
    starts: StartsView | None = None
    """The job that starts by itself with it, where that takes something from the stores (SC17)."""


@dataclass(frozen=True)
class QuestionView:
    question: OfferId
    lines: tuple[str, ...]
    answers: tuple[AnswerView, ...]
    told: str | None
    change: bool
    asks: tuple[PersonId, ...]
    place: PlaceId
    beside: Beside
    """Where the row of a changeable answer stands (SC85)."""
    asked_days: int
    """Days since it was asked, 0 on the day itself: only the day is kept (SC16)."""
    new: bool
    again: bool
    holds: str | None
    """For one that is never left."""
    soon: bool
    """Left as soon as the player has gone past it, not a day later (EN28)."""
    links: tuple[Link, ...]
    row_line: str | None = None
    """What the closed row of an answered one says (SC20). None while the question is open."""
    in_full: tuple[str, ...] = ()
    """What the opened row says of the question: its own lines, or `told` where it has none. Empty while it is open."""


@dataclass(frozen=True)
class Bar:
    """A walker's bar (2045), 0 to 100."""

    person: PersonId
    now: int
    adds: int = 0
    """What the walk puts on it, for the party it is shown with."""


@dataclass(frozen=True)
class Party:
    """One party on one card, before anybody is sent: all that the card has to say of it (SC27, SC28, EN101)."""

    people: tuple[PersonId, ...]
    odds: Odds | None
    """None for a card with no outcomes, and while nobody is picked."""
    others: tuple[tuple[PersonId, Refusal | Odds | None], ...]
    """Everybody else who could go: why they can't, or the odds with them along."""
    refusal: Refusal | None
    """Why this party can't be sent as it is."""
    out: int | None
    """Seconds from leaving to back. None: it is worked by the hour. The cold's extra day is item S's, with `cold` and `coats`."""
    cold: tuple[PersonId, ...]
    """Walkers the night is too much for. Any at all makes the walk a day longer."""
    coats: tuple[PersonId, ...]
    """Who gets the coats there are."""
    food: int
    fuel: tuple[tuple[StoreId, int], ...]
    hurts: tuple[HurtView, ...] = ()
    """Those a hurt keeps from this card, picked or not, and for how long."""
    names: Mapping[tuple[Named, str], str] = field(default_factory=dict[tuple[Named, str], str])
    unnamed: int = 0
    """How many leave beside `people` and `along`: whoever the player hasn't met."""
    """The written name of every id in it that has one, for a party asked about by itself."""
    halves: Mapping[CardId, tuple[Asked, ...]] = field(default_factory=dict[CardId, tuple[Asked, ...]])
    """The need lines that `names` holds for a card, each apart."""
    along: tuple[str, ...] = ()
    """Those who go along with `people`, by name, each as said in the middle of a sentence."""
    bars: tuple[Bar, ...] = ()
    """Of `people` and `others`, each of these as if they went too. Empty for a card whose walks put nothing on a bar."""


@dataclass(frozen=True)
class Hour:
    takes: tuple[tuple[StoreId, int | None, int], ...]
    """Each with what there is of it, as `CardView.inputs` has it."""
    makes: tuple[tuple[StoreId, int], ...]


@dataclass(frozen=True)
class CardView:
    card: CardId
    lines: tuple[str, ...]
    upside: str | None
    """What it is good for, in the one short line under its name (SC23). Not among `lines`."""
    stage: int
    stages: int | None
    inputs: tuple[tuple[StoreId, int | None, int], ...]
    """Each with what there is towards it, in the pile and the store together, and what the stage takes, with the food of a party that would leave as it starts. None: nobody has counted."""
    least: int
    most: int
    """Both 0 for a card that nobody is picked for."""
    if_empty: Party | None
    """Who goes if the player sends nobody. None: nobody does."""
    usual: tuple[PersonId, ...]
    """Who the party board opens with: those the player last sent on it, less whoever can't go now, or if none of them can, `if_empty`'s."""
    settings: Mapping[StateId, tuple[Value, ...]]
    back_at: int | None
    """When those who are out come back. None: nobody is out, and a job in the town has nobody out."""
    place: PlaceId
    group: CardGroup | None
    """None: it is on its place's page and not on the work page (SC24)."""
    changes: tuple[CardChange, ...]
    matters: Matters
    ready_at: int | None
    """When the stage under way is done, or in the opening the round that the player's mix is on."""
    out: tuple[PersonId, ...]
    stage_rows: tuple[StageView, ...]
    if_tapped: tuple[tuple[StoreId, int], ...] | None
    """The price after the player's next tap, where that tap changes it (SC26)."""
    setting_rows: tuple[SettingView, ...]
    """`settings` as the card shows them."""
    count: str | None
    links: tuple[Link, ...]
    work: int
    """Seconds of one person's work in a stage, or in a round of a card with no stages."""
    one_tap: CardTap | None
    unfilled: Unfilled | None
    """Why the rule that is to fill it sends nobody."""
    nobody_on: bool
    no_room: bool
    laid_for: CardId | None
    """The started build that gets what it makes while its stores are full."""
    mixable: bool
    """A mix can take it in."""
    rule_takes: bool
    """A rule on anybody's day but the player's can name it."""
    press: str | None = None
    """The `on` of presses.jsonl that starting it sounds (SC87). None: the click."""
    fill: Segment | None = None
    """An everyday job's bar (show/tasks/fill.py)."""
    all_day: bool = False
    """It has the player's whole day (EN105)."""
    needs_home: bool = False
    """It needs the player, who is out (SC86)."""
    unmet_need: str | None = None
    """The first unmet need of the next stage that has words."""
    unmet_link: Link | None = None
    """To the skill's row, where that need is a level of a skill."""
    unmet_halves: Asked | None = None
    """`unmet_need`, apart."""
    cannot_go: tuple[Refusal, ...] = ()
    """Who a run that goes by itself waits for (EN89)."""
    hurts: tuple[HurtView, ...] = ()
    """The days of those of them who are hurt."""
    goes_at: int | None = None
    """When a card that goes by itself next does. None: it doesn't, or its days are over."""
    lacks: Refusal | None = None
    """What a tap would be refused with now, for a card of the opening that waits for one. None: the tap is taken, or there is none."""
    queue_as: Queueing | None = None
    cuts_in: bool = False
    """A tap of it now takes the hands from the card that has them."""
    in_next: int = 0
    job_order: JobOrder | None = None
    may_queue: bool = False
    opens_at: int | None = None
    glows: bool = False
    in_sight: bool = False
    """Its `lines` stand under its name, with nothing to open (`on_tasks`)."""
    crews_job: bool = False
    """A crew has it."""
    theirs: tuple[tuple[Named, str], ...] | None = None
    """Somebody else's job (SC24), and who does it, of those the player can name; while it has a `group` it waits for the player, and
    these are who would go (SC72). None: it is the player's business."""
    times: int | None = None
    """How often the player did it. None: it doesn't repeat by their hand."""
    progress: Progress | None = None
    """Seconds of `work` done in the round that the player's mix is on. None: the mix isn't on it, or the opening is over."""
    work_a_day: int | None = None
    """Seconds of work a day that go into it now, for a card under way that a running mix has. None: it has none to say."""
    gives: tuple[StoreId, ...] = ()
    """The stores on screen that it makes."""
    laid: Mapping[StoreId, int] = field(default_factory=dict[StoreId, int])
    """How much of `inputs` lies in the pile already, and won't come out of the store."""
    gathered_at: Mapping[StoreId, tuple[int, int | None]] = field(default_factory=dict[StoreId, tuple[int, int | None]])
    """For each short store of `inputs` that fills the pile, the rate of the two together and when there will be enough. None: nobody can say."""
    makes: tuple[tuple[StoreId, int], ...] = ()
    """What the round puts in those, in engine units, where that is sure as things are now, before there is room for it or not."""
    makes_whole: tuple[StoreId, ...] = ()
    """Those of `makes` that go in whole, past the room if need be (847). The others stop at it."""
    hour: Hour | None = None
    """What an hour of work takes and makes, for a line with no round. None: it has a round."""
    round_hour: Hour | None = None
    """What a round takes and makes by the hour, for a job that has one and never ends. None: any other, or a party's."""
    share_ask: bool = False
    """The player's mix has no share of this job, so its card asks how much of the day it gets (765)."""
    tap_takes: int | None = None
    """The seconds that the next tap takes the player alone: one step of a build. None: it has the hands, or no tap of it takes them."""
    rest_takes: int | None = None
    """The seconds that all that is left of a build's stage takes the player alone. None: a tap does the whole of it, or none does."""
    steps: int | None = None
    step_ends_at: int | None = None
    """The equal steps of a build's stage, each a tap, before it is begun too. None: as `rest_takes`, whether or not the player can work now."""
    bars: tuple[Bar, ...] = ()
    """Of everybody who has one, on the card that shows them."""
