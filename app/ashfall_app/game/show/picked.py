"""What keeps a party from leaving, for the board that asks before anybody is sent and for `Send` itself."""
from collections.abc import Mapping
from dataclasses import dataclass, replace

from ...design.cards import ByParty, Card
from ...design.ids import OPENING, PersonId, StateId
from ...economy.cardlife import parties
from ...economy.cards import Wait, asks, base, is_open, send, set_now, state_of, waits
from ...economy.hands.cut_in import busy_with, cuts_in, line_held
from ...economy.limits.floors import spare
from ...economy.stages import takes_hands
from ...economy.state import Trip
from ...economy.stores import Town
from ...engine.core.ids import CardId, StoreId
from ..actions import Refusal, Why

WHY = {parties.Why.BUSY: Why.BUSY, parties.Why.LEFT_OUT: Why.LEFT_OUT, parties.Why.GONE: Why.GONE, parties.Why.HURT: Why.HURT}


@dataclass(frozen=True)
class Picked:
    town: Town
    """As it is once these are named. A party that is out counts as back, since they are named for the trip after."""
    now: parties.Party
    trip: Trip
    takes: Mapping[StoreId, int]
    refusal: Refusal | None


def could_go(doer: ByParty) -> tuple[PersonId, ...]:
    return tuple(dict.fromkeys((*doer.come, *doer.if_empty)))


def picked(town: Town, card: Card, people: tuple[PersonId, ...]) -> Picked | Refusal:
    """A Refusal is for what no party could be: the card takes none, or not these."""
    if not isinstance(card.doer, ByParty) or card.at_share or not is_open(town, card):
        return Refusal(Why.GONE)
    if len(set(people)) < len(people):
        return Refusal(Why.BAD_SHAPE)
    if not set(people) <= set(could_go(card.doer)):
        return Refusal(Why.NOT_OFFERED)
    was, economy = state_of(town.economy, card.id), send(town.economy, card.id, people)
    named = replace(state_of(economy, card.id), trip=None)
    there = replace(town, economy=replace(economy, cards={**economy.cards, card.id: named}))
    now = parties.party_now(there, card)
    trip = Trip(now.people, now.along, economy.time, economy.time + base(card, town.facts), set_now(card, town.facts))
    takes = asks(there, card, trip)
    if not_built(card):
        refusal = Refusal(Why.NOT_BUILT)
    elif was.trip and card.stages is not None:
        refusal = Refusal(Why.GONE)
    else:
        refusal = _cant_go(town, card, now) or (None if was.trip else _cant_start(there, card, takes))
    return Picked(there, now, trip, takes, refusal)


def not_built(card: Card) -> bool:
    """The economy doesn't send anybody on it yet: a crew's card with outcomes, one that lands with the light, one whose places a crew
    fills, and one that is held or made up of other parties."""
    doer = card.doer
    return bool(card.outcomes) and not isinstance(doer, ByParty) or card.at_dawn or isinstance(doer, ByParty) and bool(doer.party_of or doer.held or doer.fill)


def comes_off(town: Town, card: Card) -> bool:
    """Naming nobody takes off those the player named (EN38). A card that goes once has nobody to take off once it is out."""
    state = state_of(town.economy, card.id)
    return bool(state.next_party) and not (state.trip and card.stages is not None)


def unmet(town: Town, person: PersonId) -> bool:
    """Nothing in the save says who has been met, so somebody who isn't in town is met only once they have been on a job."""
    return all(person not in (*s.next_party, *(s.trip.people if s.trip else ()), *(s.last_trip.people if s.last_trip else ()))
               for s in town.economy.cards.values())


def keeps(c: parties.Cant) -> CardId | StateId:
    """The job, or the page's own word for why."""
    return c.card or StateId(WHY[c.why].value)


def _cant_go(town: Town, card: Card, now: parties.Party) -> Refusal | None:
    """The whole party waits for whoever can't go (ruling 393), so that comes first. Somebody the player hasn't met isn't named (426)."""
    if now.missing:
        if any(c.why is parties.Why.GONE and unmet(town, c.person) for c in now.missing):
            return Refusal(Why.PARTY_SIZE)
        return Refusal(WHY[now.missing[0].why], people=tuple((c.person, keeps(c)) for c in now.missing))
    return None if now.goes else Refusal(Why.PARTY_SIZE)


def lacks(town: Town, card: Card) -> Refusal | None:
    """Why a tap of one of the opening's cards starts nothing. None too for a card of any later stretch, which keeps the tap."""
    others = tuple(why for why in waits(town, card) if why is not Wait.TAP)
    if card.stretch != OPENING:
        return None
    if card.standing:
        held = line_held(town, card)
        return Refusal(Why.BUSY, card=held) if held else None
    if not others:
        busy = busy_with(town) if takes_hands(card, town.facts) and not cuts_in(town, card) else None
        return Refusal(Why.BUSY, card=busy) if busy else None
    return Refusal(Why.SHORT, short=_short_of(town, card, asks(town, card, None))) if Wait.PILE in others else Refusal(
        Why.GREYED, waits=others, card=card.id)


def _short_of(town: Town, card: Card, takes: Mapping[StoreId, int]) -> tuple[tuple[StoreId, int], ...]:
    pile = state_of(town.economy, card.id).pile
    return tuple((s, less) for s, n in takes.items() if (less := n - pile.get(s, 0) - spare(town, s)) > 0)


def _cant_start(town: Town, card: Card, takes: Mapping[StoreId, int]) -> Refusal | None:
    short = _short_of(town, card, takes)
    if short:
        return Refusal(Why.SHORT, short=short)
    return Refusal(Why.GREYED) if set(waits(town, card)) - {Wait.PARTY, Wait.PILE} else None
