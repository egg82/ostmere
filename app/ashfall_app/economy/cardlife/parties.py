"""Who goes out on a card, who can't and why, and how long they are gone (EN41, EN42, EN43, EN46, EN106)."""
import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from enum import Enum
from fractions import Fraction

from ...design.cards import ByParty, Card
from ...design.catalogue import Catalogue
from ...design.conditions import Fact
from ...design.effects import CardTarget, Do, Effect, Event, Flow, Measured, Per, PersonTarget, StateTarget
from ...design.conditions import Fact
from ...design.evaluate import first, reads
from ...design.ids import PLAYER, PersonId
from ...engine.core.ids import CardId
from ...engine.core.units import RATE_SCALE
from ..cards import base, leaves_out, set_now, state_of
from ..settling.by_facts import LOST, lives_at, people_in
from ..settling.once import once
from ..skills.tops import paced
from ..stages import TOWN, goes_again, only_read, price, sent_by_next, stays_put
from ..state import Economy, PartyRule, Trip
from ..stores import Town, acts, number_of
from ..walkers.bar import fills as fills_bar
from .hurts import in_bed, off_work
from .on_it import on_it as on_it
from .places import barred, one_or_the_player, places_of
from .standing import Unfilled, fills, rule_for

HOUR = 3600
SECONDS = {"hours": HOUR, None: 24 * HOUR, "days": 24 * HOUR, "nights": 24 * HOUR}
"""What a rate on a walk's time counts in. One with no unit is in days (format.md, "Rates")."""
BOTH_WAYS: Mapping[Event, int] = {Event("game:crossing_one_way"): 2}
"""What happens so many times on one crossing, over the flats and back."""


TO_THE_CAMP = (PersonId("isabella"), "pair_at", "camp", ("pair_changed", "pair_settled"))
"""Who lives elsewhere for good once a state says where and either flag holds. No sheet has a field for it (830)."""


class Why(Enum):
    """Why somebody can't go on a card now."""

    BUSY = "busy"
    LEFT_OUT = "left_out"
    GONE = "gone"
    """Not in town."""
    HURT = "hurt"
    """In bed, or up and still kept from this card."""
    ALONE = "dog_alone"
    """The player goes alone or not at all, and this would put somebody beside them."""
    BAR = "bar_full"
    """The walk would fill their bar."""


@dataclass(frozen=True)
class Cant:
    person: PersonId
    why: Why
    card: CardId | None = None
    """The job that keeps them, for BUSY."""


@dataclass(frozen=True)
class Party:
    """Who would go on a card at this instant, and what is wrong with that."""

    people: tuple[PersonId, ...]
    along: tuple[PersonId, ...]
    least: int
    places: int
    cant: tuple[Cant, ...]
    """Everybody the card could take who can't go, whether or not anybody has asked for them."""
    unsent: bool
    """It waits for the player to send somebody."""
    missing: tuple[Cant, ...]
    """Those it can't leave without."""
    unfilled: Unfilled | None = None
    """Why the rule that is to fill it picks nobody."""

    @property
    def goes(self) -> bool:
        return not self.unsent and not self.missing and self.unfilled is None and self.least <= len(self.people) <= self.places


def busy_with(economy: Economy, catalogue: Catalogue, person: PersonId) -> CardId | None:
    return next((card for card, state in economy.cards.items() if state.trip and person in on_it(catalogue, state)), None)


def why_not(town: Town, card: Card, person: PersonId, people: tuple[PersonId, ...] = ()) -> Cant | None:
    """None for somebody who can go. `people` are the party so far: some walks count for whoever leads alone."""
    whole = next((c for c, s in town.economy.cards.items() if s.whole_day), None) if person == PLAYER else None
    if job := busy_with(town.economy, town.plan.catalogue, person) or whole:
        return Cant(person, Why.BUSY, job)
    if away(town, person) and not comes_in(town, card, person):
        return Cant(person, Why.GONE)
    if person in leaves_out(town, card) or barred(town, card, person):
        return Cant(person, Why.LEFT_OUT)
    if person == PLAYER and isinstance(card.doer, ByParty) and card.doer.least > 1 and PLAYER not in card.doer.alone and one_or_the_player(town, card):
        return Cant(person, Why.ALONE)
    if person in in_bed(town) or card.id in off_work(town, person):
        return Cant(person, Why.HURT)
    return Cant(person, Why.BAR) if fills_bar(town, card, person, people) else None


def _beside(person: PersonId, others: Iterable[PersonId]) -> bool:
    """Whether the player and somebody else would be together."""
    return any((p == PLAYER) != (person == PLAYER) for p in others)


def _apart(people: Iterable[PersonId], along: Iterable[PersonId]) -> tuple[PersonId, ...]:
    """Those of them who can go together, taken in their order: the player, or the others."""
    out: list[PersonId] = []
    for p in people:
        if not _beside(p, (*along, *out)):
            out.append(p)
    return tuple(out)


def together(town: Town, card: Card, people: tuple[PersonId, ...]) -> tuple[PersonId, ...]:
    """As many of them as one party of the card's can hold."""
    return _apart(people, ()) if one_or_the_player(town, card) else people


def away(town: Town, person: PersonId) -> bool:
    """Not in town."""
    return person != PLAYER and person not in people_in(town.plan.catalogue, town.facts, town.economy.hurts)


def comes_in(town: Town, card: Card, person: PersonId) -> bool:
    """A job in town that nobody else can do brings them in from the post for as long as it takes."""
    return card.place == TOWN and isinstance(card.doer, ByParty) and {*card.doer.come, *card.doer.if_empty} == {person} and lives_at(town.facts, person) == "post"


def _sent(town: Town, card: Card) -> tuple[tuple[PersonId, ...], bool, bool, PartyRule | None]:
    """What sends somebody: who was picked, the player's own tap, the card by itself, or the player's rule. With none of them nobody goes."""
    doer, state = card.doer, state_of(town.economy, card.id)
    assert isinstance(doer, ByParty)
    named = state.next_party
    if named == () and goes_again(state, card) and state.last_trip:
        named = tuple(p for p in state.last_trip.people if p != PLAYER)
    picked = tuple(p for p in named or () if not lost(town, p) and not barred(town, card, p))
    alone = doer.least == 0 and state.tapped and state.next_party is not None
    by_itself = state.next_party == () and not alone and (not stays_put(card, town.facts) or sent_by_next(town.economy, card))
    return picked, alone, by_itself, rule_for(town, card) if not picked and not alone and state.next_party is not None else None


@once
def party_now(town: Town, card: Card) -> Party:
    """Those the player picked, whole or not at all, but for the dead and whoever has gone, whose places stand empty (answer 393). With nobody picked, as many of the card's own as there are places for, once
    nobody has to be sent, or whoever the player's rule picks (EN44)."""
    doer = card.doer
    assert isinstance(doer, ByParty)
    places = places_of(town, card)
    could = (*doer.come, *(p for p in doer.if_empty if p not in doer.come))
    cant = {c.person: c for p in could if (c := why_not(town, card, p))}
    picked, alone, by_itself, rule = _sent(town, card)
    asked = [m.who.person for m in doer.along if isinstance(m.who, PersonTarget) and town.facts.holds(m.when)]
    kept_from = [c for p in asked if (c := why_not(town, card, p))]
    ruled = fills(town, card, rule, tuple(p for p in could if p not in cant), len(_ever(town, card, could)) > 1) if rule else None
    unfilled = ruled if isinstance(ruled, Unfilled) else None
    by_rule = () if ruled is None or isinstance(ruled, Unfilled) else (ruled,)
    apart = one_or_the_player(town, card)
    free = tuple(p for p in doer.if_empty if p not in cant)
    people = picked or by_rule or ((_apart(free, asked) if apart else free)[:places] if by_itself and not rule else ())
    least = 1 if len(people) == 1 and people[0] in doer.alone else min(doer.least, places)
    along = tuple(p for p in asked if p not in people and all(c.person != p for c in kept_from))
    cant |= {p: c for p in could if p not in cant and (c := why_not(town, card, p, people or (p,)))}
    if apart:
        cant |= {p: Cant(p, Why.ALONE) for p in could if p not in cant and _beside(p, (*people, *along))}
    missing = [cant[p] for p in people if p in cant] + [c for c in kept_from if c.person == PLAYER]
    return Party(people, along, least, places, tuple(cant.values()), not (picked or alone or by_itself or rule), tuple(missing), unfilled)


def comes_off(town: Town, card: Card) -> bool:
    """Naming nobody takes off who goes next (EN38): those the player named, and on an unlimited card whoever it sends by itself.
    A card that goes once has nobody to take off once it is out."""
    state = state_of(town.economy, card.id)
    if card.between is not None and (state.trip or goes_again(state, card)):
        return state.next_party is not None
    if card.stages is not None:
        return bool(state.next_party) and not state.trip
    if not isinstance(card.doer, ByParty) or only_read(card) or card.at_share or card.at_dawn or state.next_party is None:
        return False
    return bool(state.next_party) or not party_now(town, card).unsent


def restarts(town: Town, card: Card) -> bool:
    """The player has stopped it, and started again it would send somebody with nobody named."""
    state = state_of(town.economy, card.id)
    if state.next_party is not None:
        return False
    cards = {**town.economy.cards, card.id: replace(state, next_party=(), tapped=True)}
    return not party_now(replace(town, economy=replace(town.economy, cards=cards)), card).unsent


def lost(town: Town, person: PersonId) -> bool:
    """Not somebody who comes back to wait for."""
    mover, at, there, fixed = TO_THE_CAMP
    if person == mover and town.facts.value((Fact.STATE, at)) == there and any(town.facts.value((Fact.STATE, f)) for f in fixed):
        return True
    states = {name for case in town.plan.catalogue.people.get(person, ()) for name in reads(case.when) if name[0] is Fact.STATE}
    return any(town.facts.value(state) in LOST for state in states)


def goes_along(town: Town, doer: ByParty) -> bool:
    """The player goes beside whoever is picked."""
    return any(m.who == PersonTarget(PLAYER) and town.facts.holds(m.when) for m in doer.along)


def needs_player(town: Town, card: Card) -> bool:
    """A party that can't go without them: they go with it, or too few others could ever make up the least (SC86)."""
    doer = card.doer
    assert isinstance(doer, ByParty)
    if goes_along(town, doer):
        return True
    could = {*doer.come, *doer.if_empty}
    others = [p for p in _ever(town, card, could) if p != PLAYER]
    return PLAYER in could and len(others) < doer.least


def _ever(town: Town, card: Card, could: Iterable[PersonId]) -> set[PersonId]:
    """Those of them the card could ever take, busy or not."""
    return {p for p in could if not lost(town, p) and not barred(town, card, p) and p not in leaves_out(town, card)}


def leaves_now(town: Town, card: Card) -> Trip | None:
    """The party that goes out on a card as its stage could start, None while nobody does."""
    if not any(_sent(town, card)):
        return None
    party, now = party_now(town, card), town.economy.time
    return Trip(party.people, party.along, now, now + base(card, town.facts), set_now(card, town.facts)) if party.goes else None


def lasts_now(town: Town, card: Card, trip: Trip) -> int | None:
    """Seconds the next stage takes a party that is out, None when it is worked by the hour. `hours_out` stays as the party left
    with it, and the rates on that time are read at each stage."""
    if card.hours_out is None:
        return None
    stages, stage = card.stages or 1, state_of(town.economy, card.id).stage
    if stages > 1 and not first(card.work_hh, town.facts.holds) and not any(price(card, town.facts).values()):
        return 0
    whole = with_rates(town, card, trip.back_at - trip.left_at)
    return whole * (stage + 1) // stages - whole * stage // stages


def repaced(town: Town) -> Economy:
    """A party that is out on a job whose speed has changed goes on from where it is, at the new pace. The rate of its work is
    the pace its end was last reckoned at, and none the usual one."""
    out = {}
    for name, state in town.economy.cards.items():
        if state.trip is None or state.ends is None or state.held or state.work is None:
            continue
        pace = int(paced(town.plan.catalogue.cards[name], town.facts, town.plan.paced) * RATE_SCALE)
        was = state.work.rate or RATE_SCALE
        if pace != was:
            ends = town.economy.time + math.ceil(Fraction((state.ends - town.economy.time) * was, pace))
            out[name] = replace(state, ends=ends, work=replace(state.work, rate=0 if pace == RATE_SCALE else pace))
    return replace(town.economy, cards={**town.economy.cards, **out}) if out else town.economy


def with_rates(town: Town, card: Card, seconds: int) -> int:
    return int(sum(hours_of(town, card, seconds)))


def hours_of(town: Town, card: Card, seconds: int) -> tuple[Fraction, Fraction]:
    """Seconds of its own and of the crossing. A rate that sets the time stands in for the base, those that add to it come on top,
    and then those that multiply it."""
    crossing, own = Fraction(0), Fraction(seconds)
    acting = [e for e in town.plan.on_time if _reaches(card, e) and acts(town, e)]
    for effect in sorted(acting, key=lambda e: (Do.SET, Do.ADD, Do.TAKE, Do.TIMES, Do.DIVIDE).index(e.op)):
        assert isinstance(effect.amount, Fraction)
        if effect.op is Do.TIMES or effect.op is Do.DIVIDE:
            own = own * effect.amount if effect.op is Do.TIMES else own / effect.amount
            continue
        by = effect.amount * SECONDS[effect.unit] * _times(town, effect)
        if Flow.CROSSING in effect.reaches:
            crossing += -by if effect.op is Do.TAKE else by
        else:
            own = by if effect.op is Do.SET else own - by if effect.op is Do.TAKE else own + by
    return max(Fraction(0), own), max(Fraction(0), crossing)


def _reaches(card: Card, effect: Effect) -> bool:
    at = CardTarget(card.id)
    if effect.meant is not None or effect.unit not in SECONDS or effect.within and any(isinstance(w, CardTarget) for w in effect.within) and at not in effect.within:
        return False
    counted = [t for t in effect.each if isinstance(t, CardTarget)]
    if effect.per not in (Per.EACH, Per.STANDING) or counted and at not in counted:
        return False
    if any(isinstance(t, Event) and t not in BOTH_WAYS or isinstance(t, Measured) for t in effect.each):
        return False
    return at in effect.reaches or card.crosses and Flow.CROSSING in effect.reaches


def _times(town: Town, effect: Effect) -> Fraction:
    """Once for the trip, or once for each of what a state counts."""
    if any(isinstance(t, StateTarget) for t in effect.each):
        return number_of(town, effect.each)
    return Fraction(max((BOTH_WAYS[t] for t in effect.each if isinstance(t, Event)), default=1))
