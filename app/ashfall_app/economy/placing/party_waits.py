"""Whom a party job waits for that can't leave now, whoever is picked (ruling 1130)."""
from ...design.cards import ByParty, Card
from ...design.ids import PLAYER, PersonId
from ..cards import Wait, is_open, state_of, waits
from ..cardlife.parties import Cant, Why, busy_with, lost, needs_player, party_now, why_not
from ..cardlife.places import one_or_the_player, places_of
from ..stages import own_trip
from ..stores import Town

COMES_BACK = frozenset({Why.BUSY, Why.HURT, Why.BAR})


def waits_home(town: Town, card: Card) -> bool:
    """It can't go without the player, who is out on another job. A day at home that a job has whole is no trip."""
    return busy_with(town.economy, town.plan.catalogue, PLAYER) is not None and needs_player(town, card)


def ordered(town: Town, card: Card) -> bool:
    """The player has said who goes, or that they go alone, and nobody has left."""
    state = state_of(town.economy, card.id)
    return state.trip is None and (bool(state.next_party) or state.tapped and state.next_party is not None and isinstance(card.doer, ByParty) and not card.doer.least)


def waits_for_press(town: Town, card: Card) -> bool:
    """A trip of the player's own (`own_trip`) that nothing but the stores and their press keeps from leaving."""
    if not own_trip(card, town.facts) or not is_open(town, card):
        return False
    why = set(waits(town, card))
    return Wait.PARTY in why and why <= {Wait.PARTY, Wait.PILE} and why_not(town, card, PLAYER) is None


def goes_again_with(town: Town, card: Card) -> tuple[PersonId, ...]:
    """The last party, or the one person there is to pick, where they can all go once the player is home. Empty: somebody has to be picked."""
    if not isinstance(card.doer, ByParty):
        return ()
    last, could = state_of(town.economy, card.id).last_trip, tuple(dict.fromkeys((*card.doer.come, *card.doer.if_empty)))
    people = last.people if last else could if len(could) == 1 else ()
    kept = [c for p in people if (c := why_not(town, card, p, people)) and not (p == PLAYER and c.why is Why.BUSY)]
    return people if not kept and set(people) <= set(could) and card.doer.least <= len(people) <= places_of(town, card) else ()


def lacking(town: Town, card: Card) -> tuple[Cant, ...]:
    """Those whom a job that waits to be sent, or has been, can't leave without, while they are out or hurt: of the party that was named, or
    whoever goes along, or else all who could fill the places."""
    why = waits(town, card)
    if not isinstance(card.doer, ByParty) or card.at_share or card.between is not None or Wait.PARTY not in why or set(why) - {Wait.PARTY, Wait.PILE}:
        return ()
    party = party_now(town, card)
    if not party.unsent and not ordered(town, card):   # it goes by itself: only what nobody else can do waits for somebody by name
        return tuple(c for c in party.cant if not lost(town, c.person)) if len({*card.doer.come, *card.doer.if_empty}) == 1 else ()
    if missing := tuple(c for c in party.missing if c.why in COMES_BACK):
        return missing
    if ordered(town, card):
        return ()
    cant = {c.person: c for c in party.cant}
    free = [p for p in dict.fromkeys((*card.doer.come, *card.doer.if_empty)) if p not in cant]
    if any(p in card.doer.alone for p in free) or len([p for p in free if p != PLAYER] if one_or_the_player(town, card) else free) >= party.least:
        return ()
    return tuple(c for c in cant.values() if c.why in COMES_BACK)
