"""The entry points. Everything outside the four packages calls these and design.catalogue.load_catalogue, and nothing else.

`now` is seconds since the save began. A `now` before the save's own time is read as the save's time."""
from collections.abc import Mapping
from dataclasses import dataclass

from ..design.catalogue import Catalogue
from ..design.conditions import Value
from ..design.ids import PersonId, StateId
from ..economy.state import Finished
from ..economy.steps import Forecast, Odds, Stop
from ..engine.core.ids import AnswerId, CardId, LineKey, OfferId, StoreId
from ..engine.core.segments import Segment
from ..engine.mixes.mixes import Mix
from ..story.state import Said
from ..story.steps import Scene
from .actions import Action, Refusal
from .save import Save


@dataclass(frozen=True)
class Advanced:
    save: Save
    finished: tuple[Finished, ...]
    caught_up: bool
    """False: `stop` ended it early, at save.economy.time. Ask again."""


@dataclass(frozen=True)
class Visit:
    save: Save
    opened: bool
    """False: this is still the last visit, and only `lines` and scenes a card brought can be here."""
    away: int
    scenes: tuple[Scene, ...]
    """In the order they play, the coming-home scene's lines being in `coming_home`."""
    coming_home: tuple[Said, ...]
    lines: tuple[Said, ...]
    finished: tuple[Finished, ...]
    caught_up: bool
    """False: nothing was told yet and the visit hasn't begun. Ask again."""


@dataclass(frozen=True)
class Done:
    save: Save
    scenes: tuple[Scene, ...]
    lines: tuple[Said, ...]


@dataclass(frozen=True)
class StoreView:
    store: StoreId
    now: Segment
    """The page samples it against the clock."""
    cap: int | None
    sources: tuple[tuple[str, int], ...]
    """Every effect and card on the rate, adding up to it."""


@dataclass(frozen=True)
class AnswerView:
    answer: AnswerId
    lines: tuple[str, ...]
    refusal: Refusal | None
    cost: tuple[tuple[StoreId, int], ...]


@dataclass(frozen=True)
class QuestionView:
    question: OfferId
    lines: tuple[str, ...]
    answers: tuple[AnswerView, ...]
    change: bool


@dataclass(frozen=True)
class CardView:
    card: CardId
    lines: tuple[str, ...]
    stage: int
    stages: int | None
    inputs: tuple[tuple[StoreId, int, int], ...]
    """Each with what the pile has and what the stage takes."""
    people: tuple[tuple[PersonId, Refusal | None], ...]
    """Everybody who could go, and why somebody can't."""
    odds: Odds | None
    settings: Mapping[StateId, tuple[Value, ...]]
    back_at: int | None


@dataclass(frozen=True)
class View:
    """What is on screen now, words filled in, and nothing more. No id, line or condition of a record that isn't on screen is
    in it."""

    at: int
    actions: int
    goal: str
    stores: tuple[StoreView, ...]
    cards: tuple[CardView, ...]
    questions: tuple[QuestionView, ...]
    journal: tuple[Said, ...]
    mixes: tuple[Mix, ...]
    screen: tuple[Mapping[str, object], ...]
    """The page's records that hold: people at their spots, scenery, sounds, tabs."""
    words: Mapping[LineKey, str]
    """The page's own words that this view needs."""


def new_save(catalogue: Catalogue, seed: int, first_dawn: int) -> Save:
    raise NotImplementedError


def advance(save: Save, catalogue: Catalogue, now: int, stop: Stop | None = None) -> Advanced:
    """Moves time and nothing else: work, dawns, turns, cards finishing and their marks. Never a visit, so nothing is said and
    what waits for the player still waits. advance to a then b is advance to b."""
    raise NotImplementedError


def visit(save: Save, catalogue: Catalogue, now: int, opened: bool, stop: Stop | None = None) -> Visit:
    """Advances, then looks in. `opened` is True when the page has just been opened; a visit also begins an hour after the last
    request, and at the first request after a dawn."""
    raise NotImplementedError


def act(save: Save, catalogue: Catalogue, now: int, action: Action, after: int) -> Done | Refusal:
    """Visits, then applies `action` whole or not at all. `after` is the save's `actions` as the page last saw it; any other
    count is Refusal(STALE). A refusal keeps no change, the visit's included."""
    raise NotImplementedError


def view(save: Save, catalogue: Catalogue) -> View:
    """Reads and changes nothing."""
    raise NotImplementedError


def odds(save: Save, catalogue: Catalogue, card: CardId, party: tuple[PersonId, ...]) -> Odds | Refusal:
    """For the party as it is picked now, before anybody is sent."""
    raise NotImplementedError


def forecast(save: Save, catalogue: Catalogue, until: int, trying: tuple[Action, ...] = (),
             stop: Stop | None = None) -> Forecast | Refusal:
    """When things land if nobody looks in, with `trying` applied first to a copy. It runs `advance` itself, so what it says
    is what happens."""
    raise NotImplementedError
