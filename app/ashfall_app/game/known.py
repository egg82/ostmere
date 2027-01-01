"""What a save answers beyond its story: the calendar's own words, then the economy."""
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from functools import cached_property
from typing import Protocol

from ..design.catalogue import Catalogue
from ..design.conditions import Fact, Facts, Name, Value
from ..design.effects import Effect
from ..design.ids import ConsumerId, PersonId, StateId
from ..design.facts import KeptFacts
from ..design.saying.sums import Answer, no_numbers
from ..design.scenes.moves import Held
from ..design.sum_language import Ref
from ..economy import steps as economy_steps
from ..economy.bill.lines import stopped
from ..economy.cardlife.parties import busy_with
from ..economy.loop import Over
from ..economy.saying.numbers import TownNumbers
from ..economy.state import CardState, Economy
from ..economy.steps import Change, Dawn, Step
from ..economy.stores import Town
from ..engine.core.ids import CardId, StoreId
from .calendar import Calendar

AWAY: Name = (Fact.STATE, "away")
JUST_BACK: Name = (Fact.STATE, "just_back")


class Known(Protocol):
    """What the economy knows, for conditions and for what a scene moves."""

    def value(self, name: Name) -> Value | frozenset[str]:
        """STAGE, DONE, SENT, PARTY and UNPAID. None for anything else."""
        ...

    def busy(self, person: PersonId) -> CardId | None:
        """As `Facts.busy`."""
        ...

    def read(self) -> object:
        """All that `value` and `busy` are answered from. Two that have the same answer alike."""
        ...

    def measured(self, facts: Facts) -> Mapping[StateId, Value]:
        """Every state that the game counts for itself and that something works out yet. `facts` needn't have them."""
        ...

    def store(self, store: StoreId, facts: Facts) -> Held:
        """Its `room` is the store's and what the open builds' piles still want, which is what a gift can fill."""
        ...

    def due(self, cost: tuple[Effect, ...], facts: Facts) -> Mapping[StoreId, int]:
        """What all of a cost comes to in each store, above 0 and in engine units, before what is there limits it. Hours come to
        nothing here: they never stop an answer (format.md, Offers)."""
        ...

    def numbers(self, facts: KeptFacts) -> Callable[[Ref], Answer]:
        """What a line may say of the town (EN73). It raises NoNumber for what it can't answer."""
        ...

    def arcana(self) -> int:
        """The player's Arcana level (EN84)."""
        ...


class NothingKnown:
    """The neutral answer: no card touched, nobody out, every store empty and with no cap."""

    def read(self) -> object:
        return object()

    def value(self, name: Name) -> Value | frozenset[str]:
        return {Fact.BEGUN: False, Fact.STAGE: 0, Fact.DONE: False, Fact.PARTY: 0, Fact.SENT: frozenset[str]()}.get(name[0])

    def busy(self, person: PersonId) -> CardId | None:
        return None

    def measured(self, facts: Facts) -> Mapping[StateId, Value]:
        return {}

    def store(self, store: StoreId, facts: Facts) -> Held:
        return Held(0, None)

    def due(self, cost: tuple[Effect, ...], facts: Facts) -> Mapping[StoreId, int]:
        return {}

    def numbers(self, facts: KeptFacts) -> Callable[[Ref], Answer]:
        return no_numbers(facts)

    def arcana(self) -> int:
        return 0


@dataclass(frozen=True)
class FromEconomy(NothingKnown):
    """The player's levels (item E3) are still the neutral answer."""

    economy: Economy
    catalogue: Catalogue

    @cached_property
    def _stopped(self) -> frozenset[str]:
        return stopped(self.economy.unpaid, self.catalogue)

    def value(self, name: Name) -> Value | frozenset[str]:
        if name[0] is Fact.UNPAID:
            return name[1] in self.economy.unpaid
        fact, card = name[0], CardId(name[1])
        state, stages = self.economy.cards.get(card, CardState()), self.catalogue.cards[card].stages if card in self.catalogue.cards else None
        if card in self._stopped:
            state = replace(state, stage=0)
        done = stages is not None and state.stage >= stages
        card_home = card in self.catalogue.cards and self.catalogue.cards[card].home_between
        trip = state.trip or (state.last_trip if done or card_home else None)
        people = frozenset(str(p) for p in trip.people) if trip else frozenset[str]()
        answers = {Fact.BEGUN: state.begun, Fact.STAGE: state.stage, Fact.DONE: done, Fact.SENT: people, Fact.PARTY: len(people)}
        return answers.get(fact)

    def busy(self, person: PersonId) -> CardId | None:
        return busy_with(self.economy, self.catalogue, person)

    def read(self) -> object:
        return self.economy.unpaid, tuple((card, s.begun, s.stage, s.trip, s.last_trip) for card, s in self.economy.cards.items())

    def measured(self, facts: Facts) -> Mapping[StateId, Value]:
        return economy_steps.measure(self.economy, self.catalogue, facts)

    def store(self, store: StoreId, facts: Facts) -> Held:
        return economy_steps.held(self.economy, self.catalogue, facts, store)

    def due(self, cost: tuple[Effect, ...], facts: Facts) -> Mapping[StoreId, int]:
        return economy_steps.price(self.economy, self.catalogue, facts, cost)

    def numbers(self, facts: KeptFacts) -> Callable[[Ref], Answer]:
        return TownNumbers(self.economy, self.catalogue, facts)


def _run(economy: Economy, catalogue: Catalogue, facts: Facts, to: int, seed: int, watched: frozenset[StateId] | None, over: Over | None) -> Step:
    return economy_steps.run(economy, catalogue, facts, to, seed, watched, over=over)


@dataclass(frozen=True)
class Seam:
    """What the game needs of the economy. Items E3, E4 and E5 fill the rest of `known`."""

    known: Callable[[Economy, Catalogue], Known] = FromEconomy
    apply: Callable[[Economy, Catalogue, Facts, tuple[Change, ...]], Step] = economy_steps.apply
    run: Callable[[Economy, Catalogue, Facts, int, int, frozenset[StateId] | None, Over | None], Step] = _run
    dawn: Callable[[Economy, Catalogue, Facts, frozenset[Dawn], int], Step] = economy_steps.dawn
    town: Callable[[Economy, Catalogue, Facts], Town] = economy_steps.town
    users: Callable[[Economy, Catalogue, Facts, StoreId], frozenset[ConsumerId]] = economy_steps.users


class Rest:
    """The calendar's words, and the economy for everything else. `counts` is what `known` measured, by the facts `bare`."""

    def __init__(self, calendar: Calendar, known: Known, counts: Mapping[StateId, Value] | None = None, bare: KeptFacts | None = None) -> None:
        self._known = known
        self.uncounted = None if bare is None or counts is None else (bare, counts)
        self._words: dict[Name, Value] = {(Fact.STATE, str(s)): v for s, v in (counts or {}).items()}
        self._words |= {AWAY: calendar.away, JUST_BACK: calendar.just_back}

    def value(self, name: Name) -> Value | frozenset[str]:
        return self._words[name] if name in self._words else self._known.value(name)

    def busy(self, person: PersonId) -> CardId | None:
        return self._known.busy(person)

    def read(self) -> object:
        return self._words, {name: type(value) for name, value in self._words.items()}, self._known.read()
