"""Who is here, whom each crew's record names, and which town mix they are on."""
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from functools import cached_property

from ...design.cards import Crew
from ...design.conditions import Fact
from ...design.effects import CrewTarget, PersonTarget, Who
from ...design.evaluate import first
from ...design.ids import PLAYER, CrewId, PersonId
from ...design.until_change.same import Same
from ...engine.core.ids import CardId
from ..cardlife.on_it import on_it
from ..skills.pupils import pupil
from ..stages import under_way
from ..stores import Town
from . import town_mixes

_HERE = Same[tuple[PersonId, ...]]()


def in_town(town: Town) -> tuple[PersonId, ...]:
    """The player first, then the roster's order, but for those out on a job that takes time and not hands. They stay out while it
    waits between two stages."""
    cards = town.plan.catalogue.cards
    out = {who for card, state in town.economy.cards.items() if state.trip and (state.ends is not None or cards[card].hours_out is not None)
           for who in on_it(town.plan.catalogue, state)}
    here = _HERE.of(town.facts.stands, lambda: tuple(who for who, cases in town.plan.catalogue.people.items() if who != PLAYER and first(cases, town.facts.holds)))
    return tuple(who for who in (PLAYER, *here) if who not in out)


@dataclass(frozen=True)
class Crews:
    """The crews at one instant."""

    town: Town

    @cached_property
    def here(self) -> tuple[PersonId, ...]:
        return in_town(self.town)

    @cached_property
    def away(self) -> Mapping[PersonId, CardId]:
        """Those out on a job that is worked by the hour."""
        cards = self.town.plan.catalogue.cards
        return {who: card for card, state in self.town.economy.cards.items() if state.trip and under_way(state) and state.ends is None
                and not cards[card].at_share for who in on_it(self.town.plan.catalogue, state)}

    @cached_property
    def records(self) -> Mapping[CrewId, Crew]:
        """Each crew's first record that holds, in the order of the catalogue."""
        held = [record for record in self.town.plan.catalogue.crews if self.town.facts.holds(record.when)]
        first_of = {record.crew: record for record in reversed(held)}
        return {record.crew: first_of[record.crew] for record in held}

    def members(self, record: Crew, there: Iterable[PersonId]) -> tuple[PersonId, ...]:
        return tuple(who for who in there if any(self._is(m.who, who) and self.town.facts.holds(m.when) for m in record.members))

    @cached_property
    def named(self) -> Mapping[CrewId, tuple[PersonId, ...]]:
        """Those a crew's record names who are here, by crew in the order of the catalogue. Item E5 fills the places its `size` leaves over."""
        there = [who for who in self.here if who not in self.away]
        return {crew: self.members(record, there) for crew, record in self.records.items()}

    @cached_property
    def sole(self) -> Mapping[CrewId, PersonId]:
        """The crews that are one person's row and day (SC72): the record has one place, and somebody other than the player is in it."""
        sole = {crew: self.members(record, self.here) for crew, record in self.records.items() if record.size == 1}
        return {crew: there[0] for crew, there in sole.items() if len(there) == 1 and there[0] != PLAYER}

    def day_key(self, who: PersonId | CrewId) -> PersonId | CrewId:
        """Whose entry of `Economy.days` this one's day is: a crew of one is its person's until it has a mix or a rule of its own."""
        own = self.town.economy.days.get(who)
        return who if own and (own.active or own.rules) else self.sole.get(CrewId(who), who)

    def _is(self, named: Who | None, who: PersonId) -> bool:
        return isinstance(named, PersonTarget) and named.person == who or named is not None and who == self.state_names(named)

    def state_names(self, named: Who) -> object:
        return None if isinstance(named, PersonTarget | CrewTarget) else pupil(self.town.plan.catalogue, named.state, self.town.facts.value((Fact.STATE, named.state)))

    def _naming(self, who: PersonId) -> list[CrewId]:
        return [crew for crew, people in self.named.items() if who in people]

    @cached_property
    def town_mix_of(self) -> Mapping[PersonId, CrewId]:
        """Everybody who is on a town mix, whether anything is set in it or not."""
        there = [who for who in self.here if who != PLAYER and who not in self.away]
        return {who: mix for who in there if (mix := town_mixes.mix_of(self.town, who, [self.records[crew] for crew in self._naming(who)]))}
