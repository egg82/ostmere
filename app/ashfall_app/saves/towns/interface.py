"""The Towns system: an account's one save of the new game, moved to now, acted on and looked at. An account with old games alone has no
town: nothing of theirs is read here, carried over or deleted."""
from dataclasses import dataclass
from typing import Protocol

from ...design.catalogue import Catalogue
from ...db.towns import TownRow
from ...design.ids import PersonId
from ...engine.core.ids import CardId, LineKey
from ...game.actions import Action, Refusal
from ...game.page import Look
from ...game.save import Save
from ...game.told import DaySpoken
from ...game.screen import Forecast

RETRY_AFTER_S = 3


class NoTown(Exception):
    """The account has none. It begins one."""


class TownUnavailable(Exception):
    """No database, no catalogue, a save of a later build, or a row that others kept writing. Ask again."""


class ActionsLimited(Exception):
    def __init__(self, retry_after_s: int | None) -> None:
        super().__init__("too many actions just now")
        self.retry_after_s = retry_after_s


@dataclass(frozen=True)
class Now:
    """The save as it is now, and as it is stored but for time that an action sent twice found gone by."""

    save: Save


@dataclass(frozen=True)
class Behind:
    """Time ran out on the way to now. What was reached is stored, and nothing else of the request was done."""

    was: Save
    """As the request found it."""
    reached_at: int
    until_at: int


@dataclass(frozen=True)
class Refused:
    refusal: Refusal
    save: Save
    """At the time of the request. None of it was stored."""


@dataclass(frozen=True)
class Timed:
    """For each try in turn, when the card lands (None: not ever) and how far that look went. None: it can't be told."""

    each: tuple[tuple[int | None, int] | None, ...]


@dataclass(frozen=True)
class Tried:
    """A copy with the actions in it, and what comes of it. None of it was stored."""

    save: Save
    forecast: Forecast
    stood: Save
    """As it is, without the actions."""
    whole: bool
    """It looked as far as a preview ever looks. False: it was cut short, and what isn't in the forecast may still come."""


@dataclass(frozen=True)
class Seen:
    """What the page says the player has seen. The service says how each card stood, which of the pages the Book has,
    and which of the people the town's picture draws."""

    look: Look
    cards: tuple[CardId, ...] = ()
    dismissed: frozenset[LineKey] = frozenset()
    shown: frozenset[LineKey] = frozenset()
    pages: tuple[str, ...] = ()
    people: frozenset[PersonId] = frozenset()


class Towns(Protocol):
    """`row`, where a method takes one, is the town as the request's session lookup read it. None: the method reads it."""

    def catalogue(self) -> Catalogue: ...

    def begin(self, account_id: int, second_of_day: int) -> Now | Behind:
        """A new town for an account with none, then `open`. An account that has one keeps it, so a begin sent twice begins once."""
        ...

    def open(self, account_id: int, opened: bool, row: TownRow | None = None) -> Now | Behind: ...

    def act(self, account_id: int, action: Action, after: int, row: TownRow | None = None) -> Now | Behind | Refused: ...

    def stored(self, account_id: int) -> Save:
        """As the last request left it. Time isn't moved, and nothing is written."""
        ...

    def day(self, account_id: int, day: int) -> tuple[DaySpoken, ...]:
        """What was said on `day`, in the order it was said; none for a day nothing was said on."""
        ...

    def look(self, account_id: int, seen: Seen, row: TownRow | None = None) -> None: ...

    def read(self, account_id: int, after: int) -> Now | Behind | Refused:
        """The save as it would be now, for a question about it. It stores nothing, not even what a `Behind` reached: `open` does that."""
        ...

    def attempt(self, account_id: int, trying: tuple[Action, ...], after: int, as_saved: bool) -> Tried | Behind | Refused:
        """As `read`, with the actions done on a copy and looked ahead from."""
        ...

    def times(self, account_id: int, card: CardId, trying: tuple[Action, ...], after: int) -> Timed | Behind | Refused:
        """As `read`, with each action done by itself on a copy and looked ahead from until the card lands."""
        ...


class NullTowns:
    def catalogue(self) -> Catalogue:
        raise TownUnavailable("the new game isn't here")

    def begin(self, account_id: int, second_of_day: int) -> Now | Behind:
        raise TownUnavailable("the new game isn't here")

    def open(self, account_id: int, opened: bool, row: TownRow | None = None) -> Now | Behind:
        raise TownUnavailable("the new game isn't here")

    def act(self, account_id: int, action: Action, after: int, row: TownRow | None = None) -> Now | Behind | Refused:
        raise TownUnavailable("the new game isn't here")

    def stored(self, account_id: int) -> Save:
        raise TownUnavailable("the new game isn't here")

    def day(self, account_id: int, day: int) -> tuple[DaySpoken, ...]:
        raise TownUnavailable("the new game isn't here")

    def look(self, account_id: int, seen: Seen, row: TownRow | None = None) -> None:
        raise TownUnavailable("the new game isn't here")

    def read(self, account_id: int, after: int) -> Now | Behind | Refused:
        raise TownUnavailable("the new game isn't here")

    def attempt(self, account_id: int, trying: tuple[Action, ...], after: int, as_saved: bool) -> Tried | Behind | Refused:
        raise TownUnavailable("the new game isn't here")

    def times(self, account_id: int, card: CardId, trying: tuple[Action, ...], after: int) -> Timed | Behind | Refused:
        raise TownUnavailable("the new game isn't here")
