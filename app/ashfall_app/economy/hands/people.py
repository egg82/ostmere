"""Whose hands there are, and what each pair does with its time (EN52, EN81, EN97): first a job they are out on, a store that their own
job waits for, their crew's work, their mix, the town's cards. What can't be used falls to the next, but idle in a mix stays idle, and nobody on a mix the player set does the town's."""
import math
from collections.abc import Iterable, Mapping, Set
from fractions import Fraction
from functools import cached_property

from ...design.cards import ByParty, Card
from ...design.effects import CrewTarget, Do
from ...design.ids import PLAYER, CrewId, PersonId
from ...design.until_change.same import Same, both
from ...engine.core.ids import CardId
from ..cardlife.own_jobs import firsts, makers, rounds
from ..cards import all_day, is_open, state_of
from .claims import after_claims, parts_of
from ..placing import split, town_mixes
from ..placing.on_crew import Crews
from .line_runs import held_line
from .mixes import Runs, Shares, idle_by_choice, keeps_to_mix, retired, runs, shares_now, shares_of
from .pace import abilities, cannot, fit, kept_off, skill_pace, stopped_at_home
from ..noting.reads import ByReads
from ..settling.once import by_facts
from ..shares import NONE, WHOLE, Part, Worker, alike, without
from ..stages import finished, under_way
from ..state import Day
from ..stores import Town, acts

type Alike = tuple[tuple[tuple[tuple[CardId, Fraction], ...], ...], tuple[Part, ...], tuple[tuple[CardId, Fraction], ...]]
"""Plans, claims and paces."""


class Folk(Crews):
    """What each can do at one instant, and which crew has their day."""

    @cached_property
    def crew_of(self) -> Mapping[PersonId, CrewId]:
        """One each, of those they are on: the first that has work, else the first. A town mix that has their day counts as one, and one with
        nothing set has nobody's."""
        out: dict[PersonId, CrewId] = {}
        for who in self.here:
            crews, mix = [crew for crew, people in self.on.items() if who in people], self.town_mix_of.get(who)
            if mix and town_mixes.works(self.town, who, mix, self.can(who)):
                out[who] = mix
            elif crews and not mix:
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
        """Anybody's, or that of a crew that names nobody here. Of one that everybody has left, a build: its standing cards stop."""
        if isinstance(card.doer, ByParty):
            return False
        crew = self.crew_named(card)
        return card.doer.crew is None or (not self.named[crew] or crew in self.emptied and card.standing is None if crew else isinstance(card.doer.crew, CrewTarget))

    @cached_property
    def for_all(self) -> tuple[CardId, ...]:
        return tuple(card.id for card in self.open if self._for_all(card))

    @cached_property
    def for_crew(self) -> Mapping[CrewId, tuple[Card, ...]]:
        out: dict[CrewId, tuple[Card, ...]] = {}
        for card in self.open:
            if (crew := self.crew_named(card)) and self.on[crew]:
                out[crew] = (*out.get(crew, ()), card)
        return out

    @cached_property
    def of_crews(self) -> Mapping[CrewId, frozenset[CardId]]:
        """Every card of a crew that names somebody here, whether it could run now or not. One that everybody has left keeps its standing
        cards, which nobody else does (882)."""
        out: dict[CrewId, set[CardId]] = {}
        for card in self.town.plan.catalogue.cards.values():
            if (crew := self.crew_named(card)) and self.named[crew] and (card.standing or crew not in self.emptied):
                out.setdefault(crew, set()).add(card.id)
        return {crew: frozenset(cards) for crew, cards in out.items()}

    def own(self, who: PersonId) -> tuple[CardId, ...]:
        """The cards that name nobody else."""
        return self._own.get(who, ())

    @cached_property
    def _own(self) -> Mapping[object, tuple[CardId, ...]]:
        out: dict[object, list[CardId]] = {}
        for card in self.open:
            named = None if isinstance(card.doer, ByParty) or card.doer.crew is None else self._named(card.doer.crew)
            for who in {named, PLAYER} if card.at_share else (named,):
                out.setdefault(who, []).append(card.id)
        return {who: tuple(cards) for who, cards in out.items()}

    def cant_of(self, who: PersonId) -> frozenset[CardId]:
        """The cards of a skill that they can't do."""
        if who not in self._cant:
            of = abilities(self.town, who)
            self._cant[who] = frozenset(card.id for card in self.open if cannot(self.town, who, card)) if of and of.cant else frozenset()
        return self._cant[who]

    @cached_property
    def _cant(self) -> dict[PersonId, frozenset[CardId]]:
        return {}

    def can(self, who: PersonId, crew: CrewId | None = None) -> frozenset[CardId]:
        """The jobs that a rule on their day, or on this crew's of theirs, has them on. Past any other they go on with the mix."""
        if (who, crew) not in self._can:
            theirs = (card.id for card in self.for_crew.get(crew, ())) if crew else ()
            self._can[who, crew] = frozenset((*self.for_all, *self.own(who), *theirs)) - self.cant_of(who) - kept_off(self.town, who)
        return self._can[who, crew]

    @cached_property
    def _can(self) -> dict[tuple[PersonId, CrewId | None], frozenset[CardId]]:
        return {}

    def ables(self, whose: PersonId | CrewId) -> tuple[frozenset[CardId] | None, ...]:
        """What each of those whose day it is can do. One None where it is nobody's."""
        people = [who for who in self.here if whose in (who, self.town_mix_of.get(who, self.crew_of.get(who))) or self.sole.get(CrewId(whose)) == who]
        return tuple(self.can(who, self.crew_of.get(who)) for who in people) or (None,)

    def runs_of(self, whose: PersonId | CrewId) -> tuple[Runs, ...]:
        """What is on for each of those whose day it is, once where it is the same for all."""
        return tuple(runs(self.town, whose, able) for able in self.asked_of(whose, self.town.economy.days.get(whose, Day(None))))

    def asked_of(self, whose: PersonId | CrewId, day: Day) -> tuple[frozenset[CardId] | None, ...]:
        """`ables`, where `runs` reads it: for a rule on that day of anybody's but the player. Else each of them has the same on, and one stands for all."""
        return self.ables(whose) if day.rules and whose != PLAYER else (None,)

    def now_of(self, whose: PersonId | CrewId) -> Runs:
        """What is on for that day: the first of its rules that has something any of them can do."""
        each = self.runs_of(whose)
        return min(each, key=lambda now: math.inf if now.by is None else now.by)

    def work_of(self, crew: CrewId, also: tuple[CardId, ...] = (), but: Set[CardId] = frozenset(), off: Set[CardId] = frozenset()) -> tuple[Shares, ...]:
        """A job away from the town has all of them, one at a time. Else their mix, else equal parts of their cards or `works`, and `also`.
        `but`: what one of the crew can't do, and `off` what a hurt keeps them from, so that a rule on it passes them by."""
        for_all = tuple(card for card in self.for_all if card not in but)
        if crew in town_mixes.all_of(self.town.economy):
            return split.merged(self.town, crew, for_all, off)
        cards = self.for_crew.get(crew, ())
        if away := next((card.id for card in cards if card.hours_out is not None), None):
            return ({away: WHOLE},)
        able = ({card.id for card in cards} | {*for_all, *also}) - but
        if (on := runs(self.town, crew, able - off)).card is not None:
            return ({on.card: WHOLE},)
        if on.mix is not None:
            return self._that_can(shares_of(self.town, on.mix), able)
        if (day := self.day_key(crew)) != crew and ((now := runs(self.town, day, able - off)).mix is not None or now.card is not None):
            cards = tuple(card for card in cards if not card.standing)   # their mix is the crew's day: only a job under way goes before it
        works = self.records[crew].works if crew in self.records else ()
        theirs = (*(card.id for card in cards), *(card for card in works if card in self.for_all), *also)
        return alike(card for card in theirs if card not in but)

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
        crew, cant = self.crew_of.get(who), self.cant_of(who)
        open_ = tuple(card for card in (*self.for_all, *self.own(who)) if card not in cant)
        theirs = {card.id for card in self.for_crew.get(crew, ())} - cant if crew else set[CardId]()
        can, off = self.can(who, crew), kept_off(self.town, who)
        mine, idle = shares_now(self.town, who, can), idle_by_choice(self.town, who, crew, can)
        own, work = self._that_can(mine, {*open_, *theirs}), self.work_of(crew, but=cant, off=off) if crew else ()
        if work and crew and not mine and not idle and (also := rounds(self.town, who, self.own(who))):
            work = self.work_of(crew, also, cant, off)
        unset = who != PLAYER and not idle and not keeps_to_mix(self.town, who, crew, can)
        made = alike(self._makers(who, (*open_, *theirs), picked=not unset))
        now = (*own, *work) if crew and crew == self.town_mix_of.get(who) else (*work, *own)
        return (*alike(firsts(self.town, who, self.own(who))), *made, *now, *(alike(open_) if unset else ()))

    def _makers(self, who: PersonId, could: tuple[CardId, ...], picked: bool) -> tuple[CardId, ...]:
        return makers(self.town, who, lambda named: self._is(named, who), could, picked) if who != PLAYER else ()

    def times_of(self, who: PersonId, off: Set[CardId]) -> Iterable[split.Timed]:
        """Their time in parts. `off`: what a hurt keeps them from."""
        claims, mix, cant = self.claims_of(who), self.crew_of.get(who), self.cant_of(who)
        open_ = tuple(card for card in (*self.for_all, *self.own(who)) if card not in cant)
        if mix and mix == self.town_mix_of.get(who) and not self._that_can(shares_now(self.town, who, self.can(who)), {*open_}):
            first = (*alike(firsts(self.town, who, self.own(who))), *alike(self._makers(who, open_, picked=True)))
            return split.split(self.town, mix, without(first, off), open_, off, claims)
        day = without(self.day_of(who), off)
        return ((WHOLE, after_claims(day, claims, self.in_order(who)) if claims else day, claims),)

    def claims_of(self, who: PersonId) -> tuple[Part, ...]:
        """Whoever is out, or has the whole day on one stage, has no time for any."""
        stopped = stopped_at_home(self.town) if who == PLAYER else ()
        return () if who in self.away or who == PLAYER and all_day(self.town) else tuple(part for part in self._claims.get(who, ()) if part.card not in stopped)

    @cached_property
    def _claims(self) -> Mapping[PersonId, tuple[Part, ...]]:
        there = tuple(who for who in self.here if who not in self.away)
        moved = {crew: self.members(record, self.here) for crew, record in self.records.items() if not self.heads(crew)}
        others = tuple(sorted(there, key=lambda who: (who == PLAYER, self.town_mix_of.get(who) != town_mixes.FIRST)))
        return parts_of(self.town, there, self.on, {card.id for card in self.open}, self.left, moved, others)

    def quick(self, who: PersonId, card: Card | None = None) -> Fraction:
        """What the rates on their crew's speed make an hour of theirs worth, and on a `card` what their skill makes it."""
        crew, by = self.crew_of.get(who), skill_pace(self.town, who, card) if card else WHOLE
        return by if crew is None else by * by_facts(self.town, _QUICK, crew, lambda: _quick(self.town, crew))

    def in_order(self, who: PersonId) -> bool:
        """What they do first is a mix that somebody has set, not equal parts."""
        crew = self.crew_of.get(who)
        now = runs(self.town, crew if crew and self.work_of(crew) else who, self.can(who, crew))
        return now.mix is not None or now.card is not None


def _quick(town: Town, crew: CrewId) -> Fraction:
    by, target = WHOLE, CrewTarget(crew)
    for effect in town.plan.catalogue.speeds:
        if effect.op is Do.TIMES and target in effect.reaches and isinstance(effect.amount, Fraction) and acts(town, effect):
            by *= effect.amount
    return by


_FOLK = Same[Folk](6, both)
_QUICK = Same[dict[object, Fraction]]()


def folk_of(town: Town) -> Folk:
    """The town's one Folk for as long as its facts stand: one page asks some hundred times. By the very town, since what a Folk hasn't
    worked out yet it reads from the town that it was made for."""
    return _FOLK.of((town, town.facts.stands), lambda: Folk(town))


def anothers(town: Town) -> frozenset[CardId]:
    """The jobs of the crews that the player isn't in."""
    folk = folk_of(town)
    return frozenset[CardId]().union(*(cards for crew, cards in folk.of_crews.items() if crew != folk.crew_of.get(PLAYER)))


def jobs_of_crews(town: Town) -> tuple[Mapping[CrewId, frozenset[CardId]], frozenset[CardId]]:
    """The jobs of each crew, and those of the crew that the player is in."""
    folk = folk_of(town)
    return folk.of_crews, folk.of_crews.get(folk.crew_of.get(PLAYER, CrewId("")), frozenset())


def _hands(town: Town) -> tuple[Worker, ...]:
    folk, cards = folk_of(town), town.plan.catalogue.cards
    out: dict[Alike, list[tuple[PersonId, Fraction]]] = {}
    for who in folk.here:
        able = fit(town, who) * folk.quick(who)
        for part, plans, on in folk.times_of(who, kept_off(town, who)):
            if able and (plans or on):
                paces = {card: by for plan in plans for card in plan if (by := skill_pace(town, who, cards[card])) != WHOLE}
                out.setdefault((tuple(tuple(plan.items()) for plan in plans), on, tuple(paces.items())), []).append((who, able * part))
    return tuple(Worker(tuple(people), tuple(dict(plan) for plan in plans), claims, dict(paces)) for (plans, claims, paces), people in out.items())


hands_now = ByReads(_hands).of
"""Everybody who works, those who spend their time alike together. Whoever rests for a part of it is there twice."""


def crews_by(town: Town) -> Mapping[PersonId, CrewId]:
    """The one crew each of those here is listed under."""
    return folk_of(town).crew_of


def one_named(town: Town) -> Mapping[CrewId, PersonId]:
    """`Folk.sole`."""
    return folk_of(town).sole


def day_key(town: Town, who: PersonId | CrewId) -> PersonId | CrewId:
    """`Folk.day_key`."""
    return folk_of(town).day_key(who)


def crews_now(town: Town) -> Mapping[CrewId, tuple[PersonId, ...]]:
    """Every crew there is now, with those here that its record names: who can be put there, not who is on it."""
    return folk_of(town).named
