"""Whose hands there are, and what each pair does with its time (EN52, EN81, EN97): first a job they are out on, a store that their own
job waits for, their crew's work, their mix, the town's cards. What can't be used falls to the next, but idle in a mix stays idle, and nobody on a mix the player set does the town's."""
from collections.abc import Iterable, Mapping, Set
from dataclasses import dataclass
from fractions import Fraction
from functools import cached_property

from ...design.cards import ByParty, Card, Crew
from ...design.conditions import Fact
from ...design.effects import CrewTarget, Do, PersonTarget, Who
from ...design.evaluate import first
from ...design.ids import PLAYER, CrewId, PersonId
from ...design.until_change.same import Same
from ...engine.core.ids import CardId
from ..cardlife.hurts import off_work
from ..cardlife.own_jobs import firsts, makers, rounds
from ..cardlife.parties import on_it
from ..cards import all_day, is_open, state_of
from .claims import parts_of
from ..needs.food_first import food_first, parted, rests
from ..placing import split, town_mixes
from .line_runs import held_line
from .mixes import Shares, idle_by_choice, keeps_to_mix, retired, runs, shares_now, shares_of
from .pace import fit
from ..shares import NONE, WHOLE, Part, Worker, alike, without
from ..skills.pupils import pupil
from ..stages import finished, under_way
from ..stores import Town, acts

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
class Folk:
    """Who is in which crew, and what each can do, at one instant."""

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

    @cached_property
    def crew_of(self) -> Mapping[PersonId, CrewId]:
        """One each: where the player last put them, else the first that names them and has work, else the first that names them. A town mix
        that has their day counts as one, and one with nothing set has nobody's."""
        out: dict[PersonId, CrewId] = {}
        for who in self.here:
            crews, placed, mix = self._naming(who), self.town.economy.placed.get(who), self.town_mix_of.get(who)
            if mix and town_mixes.works(self.town, who, mix):
                out[who] = mix
            elif crews and not mix:
                out[who] = placed if placed and placed in crews else next((crew for crew in crews if self.work_of(crew)), crews[0])
        return out

    def _naming(self, who: PersonId) -> list[CrewId]:
        return [crew for crew, people in self.named.items() if who in people]

    @cached_property
    def town_mix_of(self) -> Mapping[PersonId, CrewId]:
        """Everybody who is on a town mix, whether anything is set in it or not."""
        there = [who for who in self.here if who != PLAYER and who not in self.away]
        return {who: mix for who in there if (mix := town_mixes.mix_of(self.town, who, [self.records[crew] for crew in self._naming(who)]))}

    @cached_property
    def open(self) -> tuple[Card, ...]:
        """What hands can be on now, but for the jobs that somebody is out on. It never asks what is in the stores: a card that waits
        for its store keeps its share, and lets go of the hands by itself (settling/balance.py)."""
        busy = {card for card, state in self.town.economy.cards.items() if under_way(state)}
        return tuple(card for card in self.town.plan.catalogue.cards.values() if (card.standing or card.id in busy) and self._can_run(card))

    def _can_run(self, card: Card) -> bool:
        if card.standing is not None:
            return not card.standing.by_itself and self.town.facts.holds(card.when) and not retired(self.town, card.id) and not held_line(self.town, card.id)
        state = state_of(self.town.economy, card.id)
        if card.passes or not under_way(state) or state.ends is not None or state.held or finished(state, card) or not is_open(self.town, card):
            return False
        return not isinstance(card.doer, ByParty) or card.at_share

    def crew_named(self, card: Card) -> CrewId | None:
        """The crew whose card it is, by name or because a state names it."""
        if isinstance(card.doer, ByParty) or card.doer.crew is None:
            return None
        who = card.doer.crew
        crew = who.crew if isinstance(who, CrewTarget) else self.state_names(who)
        return next((c for c in self.named if c == crew), None)

    def _for_all(self, card: Card) -> bool:
        """Anybody's, or that of a crew nobody is in."""
        if isinstance(card.doer, ByParty):
            return False
        crew = self.crew_named(card)
        return card.doer.crew is None or (not self.named[crew] if crew else isinstance(card.doer.crew, CrewTarget))

    @cached_property
    def for_all(self) -> tuple[CardId, ...]:
        return tuple(card.id for card in self.open if self._for_all(card))

    @cached_property
    def for_crew(self) -> Mapping[CrewId, tuple[Card, ...]]:
        out: dict[CrewId, tuple[Card, ...]] = {}
        for card in self.open:
            if (crew := self.crew_named(card)) and self.named[crew]:
                out[crew] = (*out.get(crew, ()), card)
        return out

    @cached_property
    def of_crews(self) -> Mapping[CrewId, frozenset[CardId]]:
        """Every card of a crew that somebody is in, whether it could run now or not."""
        out: dict[CrewId, set[CardId]] = {}
        for card in self.town.plan.catalogue.cards.values():
            if (crew := self.crew_named(card)) and self.named[crew]:
                out.setdefault(crew, set()).add(card.id)
        return {crew: frozenset(cards) for crew, cards in out.items()}

    def own(self, who: PersonId) -> tuple[CardId, ...]:
        """The cards that name nobody else."""
        return tuple(card.id for card in self.open if card.at_share and who == PLAYER
                     or not isinstance(card.doer, ByParty) and card.doer.crew is not None and self._is(card.doer.crew, who))

    def work_of(self, crew: CrewId, also: tuple[CardId, ...] = ()) -> tuple[Shares, ...]:
        """A job away from the town has all of them, one at a time. Else their mix, else equal parts of their cards or `works`, and `also`."""
        if crew in town_mixes.all_of(self.town.economy):
            return split.merged(self.town, crew, self.for_all)
        cards = self.for_crew.get(crew, ())
        if away := next((card.id for card in cards if card.hours_out is not None), None):
            return ({away: WHOLE},)
        if (mix := runs(self.town, crew).mix) is not None:
            return self._that_can(shares_of(self.town, mix), {card.id for card in cards} | {*self.for_all, *also})
        if (day := self.day_key(crew)) != crew and ((now := runs(self.town, day)).mix is not None or now.card is not None):
            cards = tuple(card for card in cards if not card.standing)   # their mix is the crew's day: only a job under way goes before it
        works = self.records[crew].works if crew in self.records else ()
        return alike((*(card.id for card in cards), *(card for card in works if card in self.for_all), *also))

    def _that_can(self, shares: Shares, cards: set[CardId]) -> tuple[Shares, ...]:
        """The share of a card that can't run now goes to the others in proportion, whether it waits, ran out or is finished."""
        kept = {card: share for card, share in shares.items() if card in cards and share}
        more = sum(shares.values(), NONE) / sum(kept.values(), NONE) if kept else NONE
        return ({card: share * more for card, share in kept.items()},) if kept else ()

    def day_of(self, who: PersonId) -> tuple[Shares, ...]:
        """What they do, first things first."""
        if who in self.away:
            return () if state_of(self.town.economy, self.away[who]).held else ({self.away[who]: WHOLE},)
        if who == PLAYER and all_day(self.town):
            return ()
        crew, open_ = self.crew_of.get(who), (*self.for_all, *self.own(who))
        theirs = {card.id for card in self.for_crew.get(crew, ())} if crew else set[CardId]()
        mine, idle = shares_now(self.town, who), idle_by_choice(self.town, who, crew)
        own, work = self._that_can(mine, {*open_, *theirs}), self.work_of(crew) if crew else ()
        if work and crew and not mine and not idle and (also := rounds(self.town, who, self.own(who))):
            work = self.work_of(crew, also)
        unset = who != PLAYER and not idle and not keeps_to_mix(self.town, who, crew)
        made = alike(self._makers(who, (*open_, *theirs))) if unset else ()
        food = food_first(self.town, (*open_, *theirs)) if self.mix_unset(who) else ()
        now = (*own, *work) if crew and crew == self.town_mix_of.get(who) else (*work, *own)
        return (*alike(firsts(self.town, who, self.own(who))), *made, *food, *now, *(alike(open_) if unset else ()))

    def _makers(self, who: PersonId, could: tuple[CardId, ...]) -> tuple[CardId, ...]:
        return makers(self.town, who, lambda named: self._is(named, who), could)

    def mix_unset(self, who: PersonId) -> bool:
        """The mix they are on isn't one that the player set, as EN81 has it, and no job has their whole day."""
        crew = self.crew_of.get(who)
        if who == PLAYER or who in self.away or any(card.hours_out is not None for card in self.for_crew.get(crew or CrewId(""), ())):
            return False
        return not keeps_to_mix(self.town, who, crew) and all(runs(self.town, whose).card is None for whose in (who, crew) if whose)

    def rest_of(self, who: PersonId, day: tuple[Shares, ...]) -> Shares:
        """While the town is tired, half of a mix that nobody has set rests, however many jobs it has (942). A job of their own, and a store it waits for, go before it."""
        if not self.mix_unset(who) or not (rest := rests(self.town, self.for_all)) or firsts(self.town, who, self.own(who)) or self._makers(who, tuple(card.id for card in self.open)):
            return {}
        return {card: Fraction(1, 2 * len(rest)) for card in rest if any(card in plan for plan in day)}

    def times_of(self, who: PersonId, off: Set[CardId]) -> Iterable[split.Timed]:
        """Their time in parts. `off`: what a hurt keeps them from."""
        claims, mix, open_ = self.claims_of(who), self.crew_of.get(who), (*self.for_all, *self.own(who))
        if mix and mix == self.town_mix_of.get(who) and not self._that_can(shares_now(self.town, who), {*open_}):
            return split.split(self.town, mix, without(alike(firsts(self.town, who, self.own(who))), off), open_, off, claims)
        day = without(self.day_of(who), off)
        return ((*part, False) for part in parted(self.rest_of(who, day), day, claims, self.in_order(who)))

    def claims_of(self, who: PersonId) -> tuple[Part, ...]:
        """Whoever is out, or has the whole day on one stage, has no time for any."""
        return () if who in self.away or who == PLAYER and all_day(self.town) else self._claims.get(who, ())

    @cached_property
    def _claims(self) -> Mapping[PersonId, tuple[Part, ...]]:
        there = tuple(who for who in self.here if who not in self.away)
        return parts_of(self.town, there, self.named, {card.id for card in self.open})

    def quick(self, who: PersonId) -> Fraction:
        """What the rates on their crew's speed make an hour of theirs worth."""
        crew, by = self.crew_of.get(who), WHOLE
        if crew is None:
            return by
        for effect in self.town.plan.catalogue.speeds:
            if effect.op is Do.TIMES and CrewTarget(crew) in effect.reaches and isinstance(effect.amount, Fraction) and acts(self.town, effect):
                by *= effect.amount
        return by

    def in_order(self, who: PersonId) -> bool:
        """What they do first is a mix that somebody has set, not equal parts."""
        crew = self.crew_of.get(who)
        now = runs(self.town, crew if crew and self.work_of(crew) else who)
        return now.mix is not None or now.card is not None


def anothers(town: Town) -> frozenset[CardId]:
    """The jobs of the crews that the player isn't in."""
    folk = Folk(town)
    return frozenset[CardId]().union(*(cards for crew, cards in folk.of_crews.items() if crew != folk.crew_of.get(PLAYER)))


def jobs_of_crews(town: Town) -> tuple[Mapping[CrewId, frozenset[CardId]], frozenset[CardId]]:
    """The jobs of each crew, and those of the crew that the player is in."""
    folk = Folk(town)
    return folk.of_crews, folk.of_crews.get(folk.crew_of.get(PLAYER, CrewId("")), frozenset())


def hands_now(town: Town) -> tuple[Worker, ...]:
    """Everybody who works, those who spend their time alike together. Whoever rests for a part of it is there twice."""
    folk = Folk(town)
    out: dict[tuple[tuple[tuple[tuple[CardId, Fraction], ...], ...], tuple[Part, ...], bool], list[tuple[PersonId, Fraction]]] = {}
    for who in folk.here:
        able = fit(town, who) * folk.quick(who)
        for part, plans, on, keeps in folk.times_of(who, off_work(town, who)):
            if able and (plans or on):
                out.setdefault((tuple(tuple(plan.items()) for plan in plans), on, keeps), []).append((who, able * part))
    return tuple(Worker(tuple(people), tuple(dict(plan) for plan in plans), claims, keeps) for (plans, claims, keeps), people in out.items())


def crews_by(town: Town) -> Mapping[PersonId, CrewId]:
    """The one crew each of those here is listed under."""
    return Folk(town).crew_of


def one_named(town: Town) -> Mapping[CrewId, PersonId]:
    """`Folk.sole`."""
    return Folk(town).sole


def day_key(town: Town, who: PersonId | CrewId) -> PersonId | CrewId:
    """`Folk.day_key`."""
    return Folk(town).day_key(who)


def crews_now(town: Town) -> Mapping[CrewId, tuple[PersonId, ...]]:
    """Every crew there is now, with those here that its record names."""
    return Folk(town).named
