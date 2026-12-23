"""What a save answers beyond its story: the calendar's own words, then the economy."""
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Protocol

from ..design.catalogue import Catalogue
from ..design.conditions import Fact, Facts, Name, Value
from ..design.effects import Effect
from ..design.ids import PersonId
from ..design.scenes.moves import Held
from ..economy import steps as economy_steps
from ..economy.state import Economy
from ..economy.steps import Change, Step
from ..engine.core.ids import CardId, StoreId
from .calendar import Calendar

AWAY: Name = (Fact.STATE, "away")
JUST_BACK: Name = (Fact.STATE, "just_back")


class Known(Protocol):
    """What the economy knows, for conditions and for what a scene moves."""

    def value(self, name: Name) -> Value | frozenset[str]:
        """STAGE, DONE, SENT and PARTY, and every state with `measured`."""
        ...

    def busy(self, person: PersonId) -> CardId | None:
        """As `Facts.busy`."""
        ...

    def store(self, store: StoreId, facts: Facts) -> Held:
        """Its `room` is the store's and what the open builds' piles still want, which is what a gift can fill."""
        ...

    def due(self, cost: tuple[Effect, ...], facts: Facts) -> Mapping[StoreId, int]:
        """What all of a cost comes to in each store, above 0 and in engine units, before what is there limits it. Hours come to
        nothing here: they never stop an answer (format.md, Offers)."""
        ...

    def arcana(self) -> int:
        """The player's Arcana level (EN84)."""
        ...

    def on_screen(self, facts: Facts) -> tuple[CardId, ...]:
        """The cards the page shows now (EN51)."""
        ...


class NothingKnown:
    """The neutral answer: no card touched, nobody out, every store empty and with no cap."""

    def value(self, name: Name) -> Value | frozenset[str]:
        return {Fact.STAGE: 0, Fact.DONE: False, Fact.PARTY: 0, Fact.SENT: frozenset[str]()}.get(name[0])

    def busy(self, person: PersonId) -> CardId | None:
        return None

    def store(self, store: StoreId, facts: Facts) -> Held:
        return Held(0, None)

    def due(self, cost: tuple[Effect, ...], facts: Facts) -> Mapping[StoreId, int]:
        return {}

    def arcana(self) -> int:
        return 0

    def on_screen(self, facts: Facts) -> tuple[CardId, ...]:
        return ()


@dataclass(frozen=True)
class FromEconomy(NothingKnown):
    """The stores and what is paid from them. Cards and who is out on them (item E4), and what is on screen, are still the neutral
    answer."""

    economy: Economy
    catalogue: Catalogue

    def store(self, store: StoreId, facts: Facts) -> Held:
        return economy_steps.held(self.economy, self.catalogue, facts, store)

    def due(self, cost: tuple[Effect, ...], facts: Facts) -> Mapping[StoreId, int]:
        return economy_steps.price(self.economy, self.catalogue, facts, cost)


@dataclass(frozen=True)
class Seam:
    """What a visit needs of the economy. Items E4 and E5 fill the rest of `known`."""

    known: Callable[[Economy, Catalogue], Known] = FromEconomy
    apply: Callable[[Economy, Catalogue, Facts, tuple[Change, ...]], Step] = economy_steps.apply


class Rest:
    """The calendar's words, and the economy for everything else."""

    def __init__(self, calendar: Calendar, known: Known) -> None:
        self._known = known
        self._words: dict[Name, Value] = {AWAY: calendar.away, JUST_BACK: calendar.just_back}

    def value(self, name: Name) -> Value | frozenset[str]:
        return self._words[name] if name in self._words else self._known.value(name)

    def busy(self, person: PersonId) -> CardId | None:
        return self._known.busy(person)
