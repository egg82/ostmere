"""Whose hands there are, and what each pair does with its time (EN52, EN81, EN97). An hour of somebody's day goes first to a job
they are out on, then to their crew's work, then to their own mix, and then to the town's cards. What one of those can't use falls
to the next, but what a mix leaves idle stays idle, and the player's hours never go to the town's cards unasked."""
from collections.abc import Iterable, Mapping, Set
from dataclasses import dataclass
from fractions import Fraction
from functools import cached_property

from ...design.cards import ByParty, Card, Crew
from ...design.conditions import Fact
from ...design.effects import CrewTarget, Do, PersonTarget, PlaceTarget, Who
from ...design.evaluate import first
from ...design.ids import PLAYER, CrewId, PersonId, PlaceId
from ...design.until_change.same import Same
from ...engine.core.ids import CardId
from ..cardlife.hurts import off_work
from ..cardlife.parties import on_it
from ..cards import all_day, is_open, state_of
from ..limits.pot import NO_MEAL, gets
from .claims import after_claims, parts_of
from .mixes import Shares, retired, runs, shares_now, shares_of
from .pace import fit
from ..shares import NONE, WHOLE, Part, Worker
from ..skills.pupils import pupil
from ..stages import finished, under_way
from ..stores import Town, acts

FACES = {PlaceId("game:face"): (CardId("first_face"), CardId("sump"))}
"""The cards that each open one of what a crew's `per` counts. No field in the sheets says so."""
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
class _Folk:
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
    def food(self) -> tuple[CardId, ...] | None:
        """While the pot is dry (EN56): the town's cards that get food in. None while it isn't."""
        return tuple(card.id for card in self.open if gets(card)) if NO_MEAL in self.town.economy.tallies else None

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

    def _is(self, named: Who | None, who: PersonId) -> bool:
        return isinstance(named, PersonTarget) and named.person == who or named is not None and who == self._state(named)

    def _state(self, named: Who) -> object:
        return None if isinstance(named, PersonTarget | CrewTarget) else pupil(self.town.plan.catalogue, named.state, self.town.facts.value((Fact.STATE, named.state)))

    @cached_property
    def crew_of(self) -> Mapping[PersonId, CrewId]:
        """One each: where the player last put them, else the first that names them and has work, else the first that names them."""
        out: dict[PersonId, CrewId] = {}
        for who in self.here:
            crews = [crew for crew, people in self.named.items() if who in people]
            placed = self.town.economy.placed.get(who)
            if placed is not None and placed in crews:
                out[who] = placed
            elif crews:
                out[who] = next((crew for crew in crews if self.work_of(crew)), crews[0])
        return out

    @cached_property
    def open(self) -> tuple[Card, ...]:
        """What hands can be on now, but for the jobs that somebody is out on. It never asks what is in the stores: a card that waits
        for its store keeps its share, and lets go of the hands by itself (settling/balance.py)."""
        busy = {card for card, state in self.town.economy.cards.items() if under_way(state)}
        return tuple(card for card in self.town.plan.catalogue.cards.values() if (card.standing or card.id in busy) and self._can_run(card))

    def _can_run(self, card: Card) -> bool:
        if card.standing is not None:
            return not card.standing.by_itself and self.town.facts.holds(card.when) and not retired(self.town, card.id)
        state = state_of(self.town.economy, card.id)
        if card.passes or not under_way(state) or state.ends is not None or state.held or finished(state, card) or not is_open(self.town, card):
            return False
        return not isinstance(card.doer, ByParty) or card.at_share

    def _crew_named(self, card: Card) -> CrewId | None:
        """The crew whose card it is, by name or because a state names it."""
        if isinstance(card.doer, ByParty) or card.doer.crew is None:
            return None
        who = card.doer.crew
        crew = who.crew if isinstance(who, CrewTarget) else self._state(who)
        return next((c for c in self.named if c == crew), None)

    def _for_all(self, card: Card) -> bool:
        """Anybody's, or that of a crew nobody is in."""
        if isinstance(card.doer, ByParty):
            return False
        crew = self._crew_named(card)
        return card.doer.crew is None or (not self.named[crew] if crew else isinstance(card.doer.crew, CrewTarget))

    @cached_property
    def for_all(self) -> tuple[CardId, ...]:
        return tuple(card.id for card in self.open if self._for_all(card))

    @cached_property
    def for_crew(self) -> Mapping[CrewId, tuple[Card, ...]]:
        out: dict[CrewId, tuple[Card, ...]] = {}
        for card in self.open:
            if (crew := self._crew_named(card)) and self.named[crew]:
                out[crew] = (*out.get(crew, ()), card)
        return out

    @cached_property
    def of_crews(self) -> Mapping[CrewId, frozenset[CardId]]:
        """Every card of a crew that somebody is in, whether it could run now or not."""
        out: dict[CrewId, set[CardId]] = {}
        for card in self.town.plan.catalogue.cards.values():
            if (crew := self._crew_named(card)) and self.named[crew]:
                out.setdefault(crew, set()).add(card.id)
        return {crew: frozenset(cards) for crew, cards in out.items()}

    def own(self, who: PersonId) -> tuple[CardId, ...]:
        """The cards that name nobody else."""
        return tuple(card.id for card in self.open if card.at_share and who == PLAYER
                     or not isinstance(card.doer, ByParty) and card.doer.crew is not None and self._is(card.doer.crew, who))

    def work_of(self, crew: CrewId) -> tuple[Shares, ...]:
        """A job that takes the crew away from the town has all of them, one at a time. Else it is their mix, and with none equal parts of
        their own cards."""
        cards = self.for_crew.get(crew, ())
        if away := next((card.id for card in cards if card.hours_out is not None), None):
            return ({away: WHOLE},)
        if (mix := runs(self.town, crew).mix) is not None:
            return self._that_can(shares_of(self.town, mix), {card.id for card in cards} | {*self.for_all})
        return _alike(card.id for card in cards)

    def _that_can(self, shares: Shares, cards: set[CardId]) -> tuple[Shares, ...]:
        """The share of a card that can't run now goes to the others. One that is gone for good leaves its share idle."""
        kept = {card: share for card, share in shares.items() if card in cards and share}
        waits = sum((n for card, n in shares.items() if card not in cards and not retired(self.town, card)), NONE)
        more = 1 + waits / sum(kept.values(), NONE) if kept else NONE
        return ({card: share * more for card, share in kept.items()},) if kept else ()

    def day_of(self, who: PersonId) -> tuple[Shares, ...]:
        """What they do, first things first."""
        if who in self.away:
            return () if state_of(self.town.economy, self.away[who]).held else ({self.away[who]: WHOLE},)
        if who == PLAYER and all_day(self.town):
            return ()
        if who != PLAYER and self.food is not None:
            return _alike(self.food)
        crew, open_ = self.crew_of.get(who), (*self.for_all, *self.own(who))
        theirs = {card.id for card in self.for_crew.get(crew, ())} if crew else set[CardId]()
        own = self._that_can(shares_now(self.town, who), {*open_, *theirs})
        return (*(self.work_of(crew) if crew else ()), *own, *(() if who == PLAYER else _alike(open_)))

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
        if who != PLAYER and self.food is not None:
            return False
        crew = self.crew_of.get(who)
        now = runs(self.town, crew if crew and self.work_of(crew) else who)
        return now.mix is not None or now.card is not None


def _alike(cards: Iterable[CardId]) -> tuple[Shares, ...]:
    which = tuple(cards)
    return ({card: Fraction(1, len(which)) for card in which},) if which else ()


def _without(plans: tuple[Shares, ...], off: Set[CardId]) -> tuple[Shares, ...]:
    """What a hurt keeps them from has its share go to the rest of the same mix."""
    out: list[Shares] = []
    for plan in plans:
        kept = {card: share for card, share in plan.items() if card not in off}
        if kept and (left := sum(kept.values(), NONE)):
            out.append(plan if len(kept) == len(plan) else {card: share * sum(plan.values(), NONE) / left for card, share in kept.items()})
    return tuple(out)


def anothers(town: Town) -> frozenset[CardId]:
    """The jobs of the crews that the player isn't in."""
    folk = _Folk(town)
    return frozenset[CardId]().union(*(cards for crew, cards in folk.of_crews.items() if crew != folk.crew_of.get(PLAYER)))


def jobs_of_crews(town: Town) -> tuple[Mapping[CrewId, frozenset[CardId]], frozenset[CardId]]:
    """The jobs of each crew, and those of the crew that the player is in."""
    folk = _Folk(town)
    by = folk.of_crews
    return by, by.get(folk.crew_of.get(PLAYER, CrewId("")), frozenset())


def could_work(town: Town, who: PersonId) -> frozenset[CardId]:
    """The cards that `who` could have hands on now, waiting for nothing else: they are here and fit, and nothing has their whole day."""
    folk = _Folk(town)
    taken = who in folk.away or who == PLAYER and all_day(town) or sum((p.of_day for p in folk.claims_of(who)), NONE) >= WHOLE
    if taken or not fit(town, who):
        return frozenset()
    return frozenset((*folk.for_all, *folk.own(who))) - off_work(town, who)


def hands_now(town: Town) -> tuple[Worker, ...]:
    """Everybody who works, those who spend their time alike together."""
    folk = _Folk(town)
    out: dict[tuple[tuple[tuple[tuple[CardId, Fraction], ...], ...], tuple[Part, ...], bool], list[tuple[PersonId, Fraction]]] = {}
    for who in folk.here:
        claims = folk.claims_of(who)
        day = _without(folk.day_of(who), off_work(town, who))
        plans = after_claims(day, claims, folk.in_order(who)) if claims else day
        if (able := fit(town, who) * folk.quick(who)) and (plans or claims):
            alone = who == PLAYER and folk.food is not None
            """While the pot is dry their work is held to nothing that the others' is."""
            out.setdefault((tuple(tuple(plan.items()) for plan in plans), claims, alone), []).append((who, able))
    return tuple(Worker(tuple(people), tuple(dict(plan) for plan in plans), claims) for (plans, claims, _), people in out.items())


def hour_on(town: Town, card: CardId) -> Fraction:
    """The hand-hours in an hour of the player's with nothing else to do, or of the first who could where the player can't work the card."""
    folk = _Folk(town)
    could = (who for who in folk.here if card in {*folk.for_all, *folk.own(who), *(c.id for c in folk.for_crew.get(folk.crew_of.get(who, CrewId("")), ()))} - off_work(town, who))
    return next((n for who in could if (n := fit(town, who) * folk.quick(who))), WHOLE)


def room_now(town: Town, workers: tuple[Worker, ...]) -> Mapping[CardId, Fraction]:
    """The most hands there is a place for on a crew's card, for those that say so. The rest of their hands go on to the rest of the mix."""
    out: dict[CardId, Fraction] = {}
    for card in dict.fromkeys(c for worker in workers for plan in worker.plans for c in plan):
        doer = town.plan.catalogue.cards[card].doer
        if not isinstance(doer, ByParty) and doer.slots is not None:
            each = FACES[doer.per.place] if isinstance(doer.per, PlaceTarget) else ()
            opened = sum(finished(state_of(town.economy, c), town.plan.catalogue.cards[c]) for c in each) if each else 1
            out[card] = Fraction(doer.slots * opened)
    return out


def getting_food(town: Town) -> frozenset[str]:
    """Who has left what they usually do for food (EN56), and the crews they are in: what their rows say."""
    folk = _Folk(town)
    if folk.food is None:
        return frozenset()
    who = [p for p in folk.here if p != PLAYER and p not in folk.away and fit(town, p)
           and sum((c.of_day for c in folk.claims_of(p)), NONE) < WHOLE and _without(folk.day_of(p), off_work(town, p))]
    return frozenset((*who, *(folk.crew_of[p] for p in who if p in folk.crew_of)))


def crews_by(town: Town) -> Mapping[PersonId, CrewId]:
    """The one crew each of those here is listed under."""
    return _Folk(town).crew_of


def one_named(town: Town) -> Mapping[CrewId, PersonId]:
    """The crews that are one person's row and day (SC72): the record has one place, and somebody other than the player is in it."""
    folk = _Folk(town)
    sole = {crew: folk.members(record, folk.here) for crew, record in folk.records.items() if record.size == 1}
    return {crew: there[0] for crew, there in sole.items() if len(there) == 1 and there[0] != PLAYER}


def crews_now(town: Town) -> Mapping[CrewId, tuple[PersonId, ...]]:
    """Every crew there is now, with those here that its record names."""
    return _Folk(town).named
