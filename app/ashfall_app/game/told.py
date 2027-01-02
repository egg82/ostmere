"""The words of a view: scenes, talk, notes and results. Everything here has been said, or is being said now."""
from dataclasses import dataclass
from enum import Enum

from ..design.ids import BeatId, CrewId, OutcomeId, PersonId, StateId, StretchId
from ..design.opening.needs import Tone
from ..design.opening.opens import PagePart
from ..design.records import HomePart
from ..economy.state import TapRule
from ..engine.core.ids import CardId, LineKey, SkillId, StoreId
from ..engine.core.segments import Segment
from .drawn import Picture


class LinkTo(Enum):
    CARD = "card"
    QUESTION = "question"
    PLACE = "place"
    PERSON = "person"
    STORE = "store"
    SKILL = "skill"
    ROAD = "road"
    BOOK_PAGE = "book_page"
    TAB = "tab"
    """A screen of the page, by its name."""
    SCREEN = "screen"
    PART = "part"
    """A part of a screen that a note stands beside: `mix`, `rules`, `coming` or `settings`."""


@dataclass(frozen=True)
class Link:
    """A page that something on screen names (SC2)."""

    to: LinkTo
    id: str
    words: str
    """The part of the text that is tapped, as it stands there."""


class Voice(Enum):
    PERSON = "person"
    TELLING = "telling"
    JOURNAL = "journal"


@dataclass(frozen=True)
class TapOn:
    """What a line waits for (SC8). `x` and `y` are its middle in the scene's picture, in pixels."""

    name: str
    x: int
    y: int


@dataclass(frozen=True)
class Spoken:
    """A line as it is shown, numbers filled."""

    line: LineKey
    text: str
    voice: Voice
    person: PersonId | None
    """The speaker, for PERSON alone."""
    name: str | None
    """What the speaker is called as this line is said, so a name given in a scene changes at its line (SC11)."""
    face: str | None
    """The piece whose face the speaker has as this line is said: the one a picture draws them as (SC10). None for the other voices."""
    struck: bool
    tap: TapOn | None
    links: tuple[Link, ...]


@dataclass(frozen=True)
class Cause:
    """What brought a line: a card, or the question whose answer did."""

    to: LinkTo
    id: str
    words: str
    """The card's name or the answer's button, as the line was said."""


@dataclass(frozen=True)
class DaySpoken(Spoken):
    """A line of the chronicle."""

    cause: Cause | None


@dataclass(frozen=True)
class Beside:
    """The thing that a note or a changeable answer's row stands beside. It has no words: nothing of a text is tapped for it."""

    to: LinkTo
    id: str


@dataclass(frozen=True)
class HomeSpoken(Spoken):
    """A line of the coming-home scene."""

    home_part: HomePart
    leads: Beside | None = None   # of what is waiting, where a tap on it goes (SC2); None: nowhere


@dataclass(frozen=True)
class TalkSpoken(Spoken):
    """A line of this visit's talk."""

    unheard: bool
    """The page hasn't said it has shown it."""
    reply: bool
    """What an answer brought, or a question that was left: said at once and always. If not, it is a nag or chatter (ruling 612)."""


@dataclass(frozen=True)
class SceneView:
    """The one scene being played: the first of Story.unshown to have happened (town/telling.py), whole. The ones after it aren't in the view."""

    beat: BeatId
    lines: tuple[Spoken, ...]
    """Never empty (SC13)."""
    picture: Picture | None
    """None: there is no drawing of it."""
    moved: tuple[tuple[StoreId, int], ...]
    """What it put in each store, below 0 for out of it, to show at its end (SC14)."""
    at: int | None
    """When it happened, in seconds since the save began. None: not known."""
    more: bool
    """Another scene, or words of a job that ended after it, are told once it is read."""


@dataclass(frozen=True)
class EndView:
    """A screen of its own, after the visit's scenes: at the end of the last open stretch (EN159), and the close's (SC15)."""

    lines: tuple[Spoken, ...]
    button: str
    title: str | None = None
    edge: StretchId | None = None
    """The last open stretch it ends, which the page reports as looked at. None: it isn't that screen."""


@dataclass(frozen=True)
class HurtView:
    person: PersonId
    bed_until: int
    work_until: int


@dataclass(frozen=True)
class DownView:
    """Somebody off their feet now. `bed_until` None: a state puts them there, and nobody can say for how long."""

    person: PersonId
    bed_until: int | None


@dataclass(frozen=True)
class EndedView:
    """News of this visit: a job that ended (SC31), or the raids since the last look."""

    card: CardId | None
    """None: raids."""
    outcome: OutcomeId | None
    lines: tuple[Spoken, ...]
    hurts: tuple[HurtView, ...]
    replaced: bool = False
    """It is no longer at the top of the work page (ruling 559). Its card still tells it."""
    at: int = 0
    """When it ended, in seconds since the save began."""
    unheard: bool = False
    """The page hasn't said it has shown its words."""
    left_undone: bool = False
    """The job has stages still to do, so it isn't finished (SC24)."""
    brought: tuple[tuple[StoreId, int], ...] = ()
    """What the trip put in each store."""


@dataclass(frozen=True)
class CampView:
    """The camp's level, from the first one reached. Its store is no store to the page."""

    title: str
    now: Segment
    since: int
    """The store's amount at the level reached, where the bar starts."""
    to: int | None
    """At the next level. None: there is no next."""
    next: str | None
    """What the next level brings."""
    held_at: int | None
    """The amount the store stops at while the next level waits for a card. None: it doesn't wait."""
    waits: str | None
    """What is said instead of `next` once the store is there."""


@dataclass(frozen=True)
class ComingView:
    """When the next new thing comes if the player changes nothing, and never what it is."""

    at: int
    later: bool
    """It is a day off or more, which is worded another way."""


@dataclass(frozen=True)
class FeltOutView:
    """What brought a need on."""

    text: str
    leads: Beside | None


@dataclass(frozen=True)
class FeltMixView:
    """The town mix that a rule on the need is offered for too: the one with the most people among those with somebody who can do one of its jobs."""

    owner: CrewId
    waiting: tuple[int, ...]
    """As FeltView.waiting, by their place among the mix's own rules."""
    new_rule: TapRule
    """The mix's own: the first of the jobs that its people can do, which may not be the player's."""


@dataclass(frozen=True)
class FeltView:
    """A need of the player's own that is on (cold, hungry, tired)."""

    state: StateId
    name: str
    cost: str
    """What it costs while it is on, its number filled in."""
    tone: Tone
    need_out: str | None = None
    """What has run out behind it."""
    brought: FeltOutView | None = None
    """What brought it on and where that line leads (SC83). None: no word of the sheets is true of it now."""
    ends_at: int | None = None
    """When it is over at the rate of now (SC83). None: there is nothing to say."""
    ends_holding: tuple[StoreId, int, int] | None = None
    """The store it ends at an amount of, that amount and what is there (SC83)."""
    helps: tuple[CardId, ...] = ()
    """The jobs that end it, as RuleNeedView has them."""
    waiting: tuple[int, ...] = ()
    """Which of the player's rules wait on it or on the store behind it, by their place among the player's."""
    new_rule: TapRule | None = None
    for_mix: FeltMixView | None = None


@dataclass(frozen=True)
class RuleNeedView:
    """A need that has opened, on or not, and the cards on screen that meet it and that a rule can tap."""

    state: StateId
    name: str
    cards: tuple[CardId, ...]


@dataclass(frozen=True)
class OpenView:
    """What of the page has opened."""

    parts: tuple[PagePart, ...]
    skills: tuple[SkillId, ...]


@dataclass(frozen=True)
class SeasonView:
    """SC45."""

    name: str | None
    changes: tuple[str, ...]
    next: str | None
    """From the sign on."""
    days_left: int | None
    """At most. None: nothing is counting, and the card says so."""
    season_id: str
    next_id: str | None
    """With `next`."""
