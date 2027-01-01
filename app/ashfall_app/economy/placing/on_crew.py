"""Who is here, whom each crew's record names, which of them are on it, and which town mix the others are on."""
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from functools import cached_property

from ...design.cards import Card, Crew
from ...design.conditions import Fact
from ...design.effects import CrewTarget, PersonTarget, Who
from ...design.ids import PLAYER, CrewId, PersonId
from ...engine.core.ids import CardId
from ..cardlife.on_it import on_it
from ..settling.by_facts import off_for_good, people_in, said_hurt
from ..settling.counts import number
from ..settling.once import once
from ..skills.pupils import pupil
from ..stages import under_way
from ..state import CardState
from ..stores import Town
from . import town_mixes

def in_town(town: Town) -> tuple[PersonId, ...]:
    """The player first, then the roster's order, but for those out on a job that takes time and not hands. They stay out while it
    waits between two stages. Whoever is on a job that is worked by the hour is here until it is done, wherever their record has them
    since (from the post they come in for one), but for the hurt and the lost."""
    out = on_trips(town, lambda card, state: state.ends is not None or card.hours_out is not None)
    here = people_in(town.plan.catalogue, town.facts, town.economy.hurts)
    hurt = said_hurt(town.plan.catalogue, town.facts)
    came = {who for who in on_trips(town) if who not in here and who not in hurt and not off_for_good(town.facts, who)}
    return tuple(who for who in (PLAYER, *(p for p in town.plan.catalogue.people if p != PLAYER and (p in here or p in came))) if who not in out)


@once
def heads_of(town: Town, crew: CrewId) -> int:
    """`Crews.heads`."""
    return _crews_of(town).heads(crew)


@once
def _crews_of(town: Town) -> "Crews":
    return Crews(town)


def on_trips(town: Town, which: Callable[[Card, CardState], bool] = lambda card, state: True) -> frozenset[PersonId]:
    cards = town.plan.catalogue.cards
    return frozenset(who for card, state in town.economy.cards.items() if state.trip and which(cards[card], state)
                     for who in on_it(town.plan.catalogue, state))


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
        names = self._members.get(id(record))
        if names is None:
            names = self._members[id(record)] = {self._named(m.who) for m in record.members if m.who is not None and self.town.facts.holds(m.when)}
        return tuple(who for who in there if who in names)

    @cached_property
    def _members(self) -> dict[int, set[object]]:
        """Whom each record of the catalogue that was asked for names now, by its `id`."""
        return {}

    @cached_property
    def named(self) -> Mapping[CrewId, tuple[PersonId, ...]]:
        """Those a crew's record names who are here, by crew in the order of the catalogue, wherever the player has put them: who can be
        put there. Item E5 fills the places its `size` leaves over."""
        there = [who for who in self.here if who not in self.away]
        return {crew: self.members(record, there) for crew, record in self.records.items()}

    @cached_property
    def on(self) -> Mapping[CrewId, tuple[PersonId, ...]]:
        """Those of them who work there: the others have left it."""
        return {crew: tuple(who for who in people if not self.left(crew, who)) for crew, people in self.named.items()}

    @cached_property
    def emptied(self) -> frozenset[CrewId]:
        """The crews that everybody has left. One that names nobody here is none of them."""
        return frozenset(crew for crew, people in self.named.items() if people and not self.on[crew])

    def left(self, crew: CrewId, who: PersonId) -> bool:
        """The player has put somebody whom the crew names elsewhere: on a town mix, in another crew, or on a mix of their own (959). Nobody
        leaves a crew that keeps them (962), and the mix of whoever is a crew of one is that crew's."""
        put = self.town.economy.placed.get(who)
        own = town_mixes.on_own(self.town, who) and self.sole.get(crew) != who
        if put is None and not own or town_mixes.keeps(self.records[crew], who):
            return False
        if own or who != PLAYER and put in town_mixes.all_of(self.town.economy):
            return True
        naming = {name: record for name, record in self.records.items() if self.members(record, (who,))}
        return put in naming and (put != crew or any(town_mixes.keeps(record, who) for record in naming.values()))

    def heads(self, crew: CrewId) -> int:
        """How many a rate counts (884): the places of its record, less those who have left. The places that nobody is named for count,
        until everybody has left."""
        if crew not in self.records:
            return 0
        size = self.records[crew].size
        places = number(self.town.facts.value((Fact.STATE, size)) if isinstance(size, str) else size)
        there = self.members(self.records[crew], dict.fromkeys((*self.here, *on_trips(self.town))))
        gone = sum(self.left(crew, who) for who in there)
        return 0 if gone and gone == len(there) else min(places, max(places, len(there)) - gone)

    @cached_property
    def sole(self) -> Mapping[CrewId, PersonId]:
        """The crews that are one person's row and day (SC72): the record has one place, and somebody other than the player is in it."""
        sole = {crew: self.members(record, self.here) for crew, record in self.records.items() if record.size == 1}
        return {crew: there[0] for crew, there in sole.items() if len(there) == 1 and there[0] != PLAYER}

    def day_key(self, who: PersonId | CrewId) -> PersonId | CrewId:
        """Whose entry of `Economy.days` this one's day is: a crew of one is its person's until it has a mix or a rule of its own."""
        own = self.town.economy.days.get(who)
        return who if own and (own.active or own.rules) else self.sole.get(CrewId(who), who)

    def _named(self, named: Who) -> object:
        return named.person if isinstance(named, PersonTarget) else self.state_names(named)

    def _is(self, named: Who | None, who: PersonId) -> bool:
        return named is not None and who == self._named(named)

    def state_names(self, named: Who) -> object:
        return None if isinstance(named, PersonTarget | CrewTarget) else pupil(self.town.plan.catalogue, named.state, self.town.facts.value((Fact.STATE, named.state)))

    def _naming(self, who: PersonId) -> list[CrewId]:
        return [crew for crew, people in self.named.items() if who in people]

    @cached_property
    def town_mix_of(self) -> Mapping[PersonId, CrewId]:
        """Everybody who is on a town mix, whether anything is set in it or not."""
        there = [who for who in self.here if who != PLAYER and who not in self.away]
        return {who: mix for who in there if (mix := town_mixes.mix_of(self.town, who, [self.records[crew] for crew in self._naming(who)]))}
