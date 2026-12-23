"""The story's entry points, called by game/ alone. Each gives a new story, what was said, and what it asks of the economy as
`Ask` values, which game/ hands on. The story never moves a store itself."""
from dataclasses import dataclass

from ..design.cards import Sets
from ..design.catalogue import Catalogue
from ..design.conditions import Facts, Name
from ..design.effects import Effect
from ..design.ids import BeatId, PlaceId
from ..design.records import Move
from ..engine.core.ids import AnswerId, CardId, OfferId, StoreId
from .state import Finish, Progress, Result, Said, Scene, Since, Story

type Ask = Effect | Move | CardId
"""A cost or gift, a scene's gives and takes, or a finished card to reopen. An effect whose `each` is something the story does,
a scene or an answer, is asked for as it happens."""


@dataclass(frozen=True)
class Told:
    """One step of the story. The game applies `asks`, then calls again until `more` is False: a scene's takes must be
    in the stores before the next scene's versions are picked."""

    story: Story
    scenes: tuple[Scene, ...]
    lines: tuple[Said, ...]
    """Replies, talk, notes and journal pages, in the order they play."""
    asks: tuple[Ask, ...]
    changed: frozenset[Name]
    more: bool = False
    results: tuple[Result, ...] = ()
    """Each plays after the scene its card brought (EN22)."""
    progress: Progress | None = None
    """From `arrive` alone: what the next call in this visit takes."""


@dataclass(frozen=True)
class Arrival:
    """What the calendar says of this visit."""

    now: Since
    away: int
    just_back: bool
    after_night: bool
    raids: tuple[tuple[PlaceId, StoreId | None, int], ...]
    """The economy's RaidState.untold, one line for each (EN68). `game` sends RaidsTold once `more` is False."""


def begin(catalogue: Catalogue) -> Story:
    raise NotImplementedError


def card_done(story: Story, catalogue: Catalogue, facts: Facts, finish: Finish, now: Since) -> Told:
    """The outcome's sets, then the marks in order. `finish` joins `Story.owed`, and its scene and
    result line wait for somebody to look in."""
    raise NotImplementedError


def turn(story: Story, catalogue: Catalogue, facts: Facts, now: Since) -> Told:
    """A dawn's share of the story: the season's count, and the turns after the ending."""
    raise NotImplementedError


def arrive(story: Story, catalogue: Catalogue, facts: Facts, arrival: Arrival,
           progress: Progress | None) -> Told:
    """A visit's next step, None being its first: what was left, coming home, scenes, `at_once` scenes, then talk
    and new questions."""
    raise NotImplementedError


def answer(story: Story, catalogue: Catalogue, facts: Facts, question: OfferId, choice: AnswerId, now: Since) -> Told:
    """A first answer, a second asking's, or a change. game/ has already checked that it can be given and paid for."""
    raise NotImplementedError


def shown(story: Story, catalogue: Catalogue, facts: Facts, beat: BeatId, now: Since) -> Told:
    """The scene's last line has been on screen: it leaves `unshown`, and `seen` is stamped again with this day
    (SC7). Its sets and its asks went when the visit picked it."""
    raise NotImplementedError


def put(story: Story, catalogue: Catalogue, facts: Facts, sets: Sets) -> Told:
    """States something outside the story set: a card's setting, a payment's, or a measured state."""
    raise NotImplementedError
