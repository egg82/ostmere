"""The entry points. Everything outside the four packages calls these and design.catalogue.load_catalogue, and nothing else.

`now` is seconds since the save began. A `now` before the save's own time is read as the save's time."""
from dataclasses import dataclass

from ..design.catalogue import Catalogue
from ..design.ids import PersonId
from ..economy.state import Finished, Hurt
from ..economy.steps import Forecast, Stop
from ..engine.core.ids import CardId
from ..story.state import Result, Said, Scene
from .actions import Action, Refusal
from .save import Save
from .screen import Party, View


@dataclass(frozen=True)
class Advanced:
    save: Save
    finished: tuple[Finished, ...]
    caught_up: bool
    """False: `stop` ended it early, at save.economy.time. Ask again."""


@dataclass(frozen=True)
class Ended:
    """A job that ended, told once (SC31)."""

    result: Result
    hurts: tuple[Hurt, ...]
    """Who was hurt as it ended, and until when."""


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
    ended: tuple[Ended, ...]
    """Everything finished that this visit tells of, however long ago an `advance` reached it."""
    caught_up: bool
    """False: nothing was told yet and the visit hasn't begun. Ask again."""


@dataclass(frozen=True)
class Done:
    save: Save
    scenes: tuple[Scene, ...]
    lines: tuple[Said, ...]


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


def party(save: Save, catalogue: Catalogue, card: CardId, people: tuple[PersonId, ...]) -> Party | Refusal:
    """For the party as it is picked now, before anybody is sent. A Refusal is for the card; one person's is in the Party."""
    raise NotImplementedError


def forecast(save: Save, catalogue: Catalogue, until: int, trying: tuple[Action, ...] = (),
             stop: Stop | None = None) -> Forecast | Refusal:
    """When things land if nobody looks in, with `trying` applied first to a copy. It runs `advance` itself, so what it says
    is what happens."""
    raise NotImplementedError
