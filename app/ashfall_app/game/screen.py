"""What a visit's page is given to draw, worked out from a save by `game.api.view`. Amounts are engine units and times are
seconds since the save began, unless a field says otherwise."""
from collections.abc import Mapping
from dataclasses import dataclass, field

from ..design.effects import Target
from ..design.ids import BillId, ConsumerId, PlaceId
from ..economy.state import Mix, Orders
from ..economy.steps import Forecast as Forecast
from ..engine.core.ids import CardId, MixId, SkillId, StoreId
from ..engine.core.segments import Segment
from ..design.parts.presses import Press
from .drawn import PersonView, Picture, PlaceView, SheetView, SoundView
from .views.book import PartView
from .told import Beside, CampView, ComingView, DownView, EndedView, EndView, FeltView, HomeSpoken, OpenView, RuleNeedView, SceneView, SeasonView, Spoken, TalkSpoken
from .views.choices import Asked, CardView, QuestionView
from .views.notes import NoteView
from .work import ClaimView as ClaimView, DayView, GuardView, Named, QueueView, ScreenView, SettingView


EATING = "eating"
"""The line under meals for what everybody eats: its `id`, and the one line with no name of its own."""


@dataclass(frozen=True)
class DrainView:
    """A line under a store: what takes from it all the time (SC82)."""

    id: str
    row: str | None
    """Its row among `sources`, which the store's opened row leaves out, and what it is named by. None for what everybody eats."""
    out: bool
    rate: int
    """What it takes an hour, as `sources` has a rate."""
    movable: bool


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
    """The cards on screen that give it, trips left out (SC40, 1105)."""
    split: tuple[tuple[ConsumerId, int], ...]
    """Who shares it and each one's basis points, empty for a store that nothing shares."""
    fills_at: int | None
    empties_at: int | None
    new: bool
    camp: bool = False
    """Drawn as the camp's bar (`View.camp`), and as no store."""
    rated: bool = True
    """False for hours and carts, which are no store to the player: only how much is left (525)."""
    rounded_up: bool = False
    """Its count is said rounded up, its price and its bars aren't (774)."""
    find: bool = False
    """It comes by a find: the page lists it after the others, and not at all with none left (SC46)."""
    raid: str | None = None
    """How often raids come and what one tonight would take of it. No part of its rate."""
    kept: str | None = None
    """What of it is kept, and for whom. No part of its rate."""
    wants: tuple[tuple[str | None, int], ...] = ()
    """An empty store that somebody goes short of: each taker, by row as `sources`, with what it would take (SC46)."""
    carted: int = 0
    """What of its rate carts (667) and a rule's loads take a load at a time: in `sources`, `fills_at` and `empties_at`, and not in `now`. Not above 0."""
    held: tuple[tuple[CardId, int], ...] = ()
    """What each entry of Next holds of it, in the list's order (SC46)."""
    drains: tuple[DrainView, ...] = ()
    """The first fed first."""
    rate_until: int | None = None
    """When what moves it now is known to end: nothing is said to happen past here (953)."""


@dataclass(frozen=True)
class SkillView:
    skill: SkillId
    level: int
    top: int
    now: Segment
    """Experience in thousandths of a hand-second, stopping at the next level."""
    level_from: int
    """Where this level began, in the same units."""
    level_to: int | None
    """None at the top."""
    brings: str | None
    """What the next level brings, or that there is none. None for a level that makes nothing faster."""
    raised_by: tuple[CardId, ...]
    """The cards on screen that raise it."""


@dataclass(frozen=True)
class DayBar:
    """The player's day (EN53, SC42)."""

    claims: tuple[ClaimView, ...]
    """In the order they are filled. Over the whole, the last fails first."""
    hands: tuple[int, int] | None
    """People free, and jobs that need somebody. None before the sheets show it."""
    idle: int
    """The part of the day that nothing takes, in basis points."""
    empty: tuple[CardId, ...]
    """The cards of the running mix whose share nothing can take now (SC43)."""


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
    place: str | None
    """The word for where it goes: a place on the list, `fuel` for the cart of it, or where the bend or the camp is."""
    loses: tuple[tuple[StoreId, int], ...]
    guards: tuple[str, ...]
    """The words for what stands at that place. Empty: unguarded."""
    guard_rows: tuple[GuardView, ...]
    """The guards of the road that are paid for, each with what it costs."""
    words: tuple[str, ...] = ()
    """What stands on the road's page."""
    forecast: bool = True
    """Off where only the words are known: the four above and `turned` say nothing then."""
    turned: bool = False
    setting: SettingView | None = None
    """What is picked on the road's page."""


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
    top_line: Spoken | None
    """The last scene's last line, while it came after every card's words: the top of the opening's work page."""
    stood: tuple[Spoken, ...]
    """The newest lines that have been in the strip (SC77), oldest first: what a page that is loaded again says first."""
    talk: tuple[TalkSpoken, ...]
    """This visit's talk, nag and raid lines. Nothing says which is which, because they look the same (SC49)."""
    notes: tuple[NoteView, ...]
    book: tuple[PartView, ...]
    goal_links: tuple[Beside, ...]
    """Where a tap on the goal goes, while that is on screen (SC44). One or none."""
    goal_counts: tuple[tuple[int, int], ...]
    """(have, of) for each count a scene waits on (game/show/head/counted.py)."""
    picture: Picture | None
    people: tuple[PersonView, ...]
    places: tuple[PlaceView, ...]
    map: tuple[SheetView, ...]
    sounds: tuple[SoundView, ...]
    """The latest stretch's first. The page plays the first four beds and the first music that belong where it is."""
    presses: tuple[Press, ...]
    """The sounds of the page's own buttons (SC87), each `on` once."""
    screens: tuple[ScreenView, ...]
    days: tuple[DayView, ...]
    """The player's first."""
    greyed_mixes: Mapping[MixId, tuple[CardId, CardId]]
    """Each that has stopped, with the job in it that is over and the one that took its place (SC43)."""
    stop_lesson: MixId | None = None
    """The mix that has stopped, while the page says what to do with one, as nobody has dealt with one yet (SC43)."""
    away_on: CardId | None = None
    """The job the player is out on. None: they are in town (SC86)."""
    finished_parts: frozenset[CardId] = frozenset()
    """The cards in the mixes whose job is done or gone for good."""
    spare_mixes: frozenset[MixId] = frozenset()
    """The mixes with nothing in them that nothing names (803)."""

    @property
    def others_jobs(self) -> tuple[CardId, ...]:
        """The jobs of others that wait for the player, for the top of Town (SC72), in the order of `cards`."""
        return tuple(card.card for card in self.cards if card.theirs is not None and card.group is not None)
    down: tuple[DownView, ...] = ()
    """Those off their feet now."""
    felt: tuple[FeltView, ...] = ()
    rule_needs: tuple[RuleNeedView, ...] = ()
    """What a rule can wait on besides a store and the season."""
    halves: Mapping[CardId, tuple[Asked, ...]] = field(default_factory=dict[CardId, tuple[Asked, ...]])
    """The need lines that `names` holds for a card, each apart."""
    camp: CampView | None = None
    """In the sheets' order. `needs` is what places need, and these are the player's own."""
    coming: ComingView | None = None
    """None: nothing is known to come by itself, or the opening is over."""
    opened: OpenView | None = None
    """None: the opening is over, and every part of the page is open."""
    rim_top: tuple[str, ...] = ()
    """The Rim screen's own words, over its bars (SC36). They aren't also among `notes`."""
    queue: QueueView = QueueView()
    rim_under: tuple[str, ...] = ()
