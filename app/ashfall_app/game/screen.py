"""What a visit's page is given to draw, worked out from a save by `game.api.view`. Amounts are engine units and times are
seconds since the save began, unless a field says otherwise."""
from collections.abc import Mapping
from dataclasses import dataclass, field

from ..design.conditions import Value
from ..design.effects import Target
from ..design.ids import BillId, ConsumerId, EffectId, PersonId, PlaceId, StateId
from ..economy.state import Mix, Orders
from ..economy.steps import Forecast as Forecast
from ..economy.steps import Landing, Odds
from ..engine.core.ids import AnswerId, CardId, MixId, OfferId, SkillId, StoreId
from ..engine.core.segments import Segment
from .actions import Refusal
from .drawn import PersonView, Picture, PlaceView, SheetView, SoundView
from .told import CampView, EndedView, EndView, FeltView, HomeSpoken, HurtView, Link, NoteView, OpenView, PartView, SceneView, Spoken
from .work import (
    CardChange,
    CardGroup, CardTap,
    DayView,
    Queueing,
    QueueView,
    GuardView,
    Matters,
    Named,
    ScreenView,
    SettingView,
    StageView,
)


@dataclass(frozen=True)
class StoreView:
    store: StoreId
    place: PlaceId | None
    """The outpost whose own store it is, None for the town's (SC46)."""
    now: Segment | None
    """The page samples it against the clock, and reads from it how long the store lasts. None: nobody has counted it yet."""
    cap: int | None
    sources: tuple[tuple[str | None, int], ...]
    """The rows of the rate, adding up to it: each card on screen that is on it, then what they don't account for as one row
    with None (SC46)."""
    made_by: tuple[CardId, ...]
    """The cards on screen that make it (SC40)."""
    split: tuple[tuple[ConsumerId, int], ...]
    """Who shares it and each one's basis points, empty for a store that nothing shares."""
    fills_at: int | None
    empties_at: int | None
    new: bool
    camp: bool = False
    """Drawn as the camp's bar (`View.camp`), and as no store."""
    rated: bool = True
    """False for hours and carts, which are no store to the player: only how much is left (525)."""
    went_out: tuple[str, ...] = ()
    """The words for what has gone out for want of it, in the order it went (477)."""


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


@dataclass(frozen=True)
class QuestionView:
    question: OfferId
    lines: tuple[str, ...]
    answers: tuple[AnswerView, ...]
    told: str | None
    change: bool
    asks: tuple[PersonId, ...]
    place: PlaceId
    about: PersonId | None
    """Whose page a changeable answer is on. None: the place's (SC20)."""
    asked_at: int
    new: bool
    again: bool
    holds: str | None
    """For one that is never left."""
    soon: bool
    """Left as soon as the player has gone past it, not a day later (EN28)."""
    links: tuple[Link, ...]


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
    """The written name of every id in it that has one, for a party asked about by itself."""


@dataclass(frozen=True)
class CardView:
    card: CardId
    lines: tuple[str, ...]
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
    """Who the party board opens with: those the player last sent on it, less whoever can't go now, or else `if_empty`'s."""
    settings: Mapping[StateId, tuple[Value, ...]]
    back_at: int | None
    """When those who are out come back. None: nobody is out, and a job in the town has nobody out."""
    place: PlaceId
    group: CardGroup | None
    """None: it is on its place's page and not on the work page (SC24)."""
    changes: tuple[CardChange, ...]
    matters: Matters
    ready_at: int | None
    """When the stage under way is done."""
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
    nobody_on: bool
    lacks: Refusal | None = None
    """What a tap would be refused with now, for a card of the opening that waits for one. None: the tap is taken, or there is none."""
    queue_as: Queueing | None = None
    opens_at: int | None = None
    glows: bool = False


@dataclass(frozen=True)
class SkillView:
    skill: SkillId
    level: int
    top: int
    now: Segment
    """Experience, stopping at the top."""


@dataclass(frozen=True)
class ClaimView:
    source: EffectId | CardId
    share_bp: int
    fails: bool


@dataclass(frozen=True)
class DayBar:
    """The player's day (EN53, SC42)."""

    claims: tuple[ClaimView, ...]
    """In the order they are filled. Over the whole, the last fails first."""
    hands: tuple[int, int] | None
    """People free, and jobs that need somebody. None before the sheets show it."""


@dataclass(frozen=True)
class BillRow:
    line: BillId
    price: tuple[tuple[StoreId, int], ...]
    hours: int
    """Hand-seconds, for a price in hours."""
    unpaid: bool
    """It can be paid from the list on any day."""


@dataclass(frozen=True)
class BillView:
    due_at: int | None
    """The next dawn that takes any of it. None: only a turn of the season does."""
    rows: tuple[BillRow, ...]
    """In the player's order."""


@dataclass(frozen=True)
class RaidView:
    """Where the next raid on one road would go, and never what the place is worth to it (EN67)."""

    road: PlaceId
    place: PlaceId | None
    loses: tuple[tuple[StoreId, int], ...]
    guards: tuple[StateId, ...]
    guard_rows: tuple[GuardView, ...]
    """Every guard the road can have, those in `guards` being on."""


@dataclass(frozen=True)
class SeasonView:
    """SC45."""

    name: str | None
    changes: tuple[str, ...]
    next: str | None
    """From the sign on."""
    days_left: int | None
    """At most. None: nothing is counting, and the card says so."""


@dataclass(frozen=True)
class NeedView:
    """What one place or thing is filled with against what it needs: a bar on the Rim screen (SC36), or a thing a working feeds."""

    who: Target
    needs: int
    arrived: int
    on_road: int
    short_at: int | None
    """When it goes short. The lowest goes first."""
    name: str
    place: PlaceId | None


@dataclass(frozen=True)
class View:
    """What is on screen now, words filled in, and nothing more. No id, line or condition of a record that isn't on screen is
    in it."""

    at: int
    actions: int
    goal: str | None
    season: SeasonView | None
    """None until `season_card` of the sheets shows it."""
    stores: tuple[StoreView, ...]
    skills: tuple[SkillView, ...]
    cards: tuple[CardView, ...]
    questions: tuple[QuestionView, ...]
    day: DayBar
    mixes: tuple[Mix, ...]
    orders: Orders
    """What SetOrder and SplitStore change, holding only what is on screen."""
    bill: BillView | None
    """None before the season's bill begins, after the last, and while nothing is on it."""
    raids: tuple[RaidView, ...]
    needs: tuple[NeedView, ...]
    words: Mapping[str, str]
    """The page's own words that this view needs."""
    town: str
    """The name the story has given the town by now (SC71)."""
    names: Mapping[tuple[Named, str], str]
    """The written name of every id in the view, and of no other. Somebody who hasn't given a name has the sheets' `name` (SC11)."""
    home: tuple[HomeSpoken, ...]
    """The coming-home scene, played before `scene`, its parts in HomePart's order. Empty on a visit without one (SC54)."""
    scene: SceneView | None
    end: EndView | None
    ended: tuple[EndedView, ...]
    talk: tuple[Spoken, ...]
    """This visit's talk, nag and raid lines. Nothing says which is which, because they look the same (SC49)."""
    notes: tuple[NoteView, ...]
    book: tuple[PartView, ...]
    goal_links: tuple[Link, ...]
    landings: tuple[Landing, ...]
    """For each open goal's card, if the player changes nothing (SC40)."""
    picture: Picture | None
    people: tuple[PersonView, ...]
    places: tuple[PlaceView, ...]
    map: tuple[SheetView, ...]
    sounds: tuple[SoundView, ...]
    """The latest stretch's first. The page plays the first two beds and the first music that belong where it is."""
    screens: tuple[ScreenView, ...]
    days: tuple[DayView, ...]
    """The player's first."""
    greyed_mixes: Mapping[MixId, CardId]
    """Each with the retired card it holds (SC43)."""
    felt: tuple[FeltView, ...] = ()
    camp: CampView | None = None
    """In the sheets' order. `needs` is what places need, and these are the player's own."""
    opened: OpenView | None = None
    """None: the opening is over, and every part of the page is open."""
    rim_top: tuple[str, ...] = ()
    """The Rim screen's own words, over its bars (SC36). They aren't also among `notes`."""
    queue: QueueView = QueueView()
    rim_under: tuple[str, ...] = ()
