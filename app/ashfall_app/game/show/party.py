"""One party on one card before anybody is sent (SC27): what the economy would do with it if it were sent now. Of those who aren't in
town only one that the card needs is named: the player may not have met the others."""
from collections.abc import Mapping
from dataclasses import replace

from ...design.cards import ByParty, Card
from ...design.catalogue import Catalogue
from ...design.ids import PersonId, StateId
from ...economy.cardlife import parties
from ...economy.cards import asks, base, is_open, set_now, state_of
from ...economy.limits.floors import spare
from ...economy.state import Trip
from ...economy.stores import Town
from ...engine.core.ids import CardId, StoreId
from ..actions import Refusal, Why
from ..known import Seam
from ..save import Save
from ..screen import Party
from ..work import Named
from .desk import Desk, desk
from .said import called

MEALS = StoreId("meals")
CANT = "cant_now"
"""The page's word for a `why` that the sheets have no word of its own for."""
WHY = {parties.Why.BUSY: Why.BUSY, parties.Why.LEFT_OUT: Why.LEFT_OUT, parties.Why.GONE: Why.GONE}


def party(save: Save, catalogue: Catalogue, card_id: CardId, people: tuple[PersonId, ...]) -> Party | Refusal:
    d, card = desk(save, catalogue, Seam()), catalogue.cards.get(card_id)
    if card is None or card not in d.cards or not isinstance(card.doer, ByParty) or card.at_share or not is_open(d.at.town, card):
        return Refusal(Why.GONE)
    could = tuple(dict.fromkeys((*card.doer.come, *card.doer.if_empty)))
    if len(set(people)) < len(people):
        return Refusal(Why.BAD_SHAPE)
    if not set(people) <= set(could):
        return Refusal(Why.NOT_OFFERED)
    town = _picked(d.at.town, card, people)
    now = parties.party_now(town, card)
    trip = Trip(now.people, now.along, save.economy.time, save.economy.time + base(card, town.facts), set_now(card, town.facts))
    takes = asks(town, card, trip)
    on_top = {s: more for s, n in takes.items() if (more := n - asks(town, card, None).get(s, 0)) > 0}
    cant = {c.person: _cant(c) for c in now.cant}
    others = tuple((p, why) for p in could if p not in now.people and ((why := cant.get(p)) is None or why.why is not Why.GONE))
    return Party(
        people=now.people, odds=None, others=others, refusal=_refusal(town, card, now, takes), out=_out(town, card, trip), cold=(), coats=(),
        food=on_top.get(MEALS, 0), fuel=tuple((s, n) for s, n in on_top.items() if s != MEALS), names=_names(d, card, (*now.people, *(p for p, _ in others)), now, takes))


def _picked(town: Town, card: Card, people: tuple[PersonId, ...]) -> Town:
    """The town with these named and nobody named before them."""
    state = replace(state_of(town.economy, card.id), next_party=people)
    return replace(town, economy=replace(town.economy, cards={**town.economy.cards, card.id: state}))


def _cant(c: parties.Cant) -> Refusal:
    return Refusal(WHY[c.why], people=((c.person, _keeps(c)),))


def _keeps(c: parties.Cant) -> CardId | StateId:
    """The job, or the page's own word for why."""
    return c.card or StateId(WHY[c.why].value)


def _refusal(town: Town, card: Card, now: parties.Party, takes: Mapping[StoreId, int]) -> Refusal | None:
    """The whole party waits for whoever can't go (ruling 393), so that comes first."""
    if now.missing:
        return Refusal(WHY[now.missing[0].why], people=tuple((c.person, _keeps(c)) for c in now.missing))
    if not now.goes:
        return Refusal(Why.PARTY_SIZE)
    pile = state_of(town.economy, card.id).pile
    short = tuple((s, less) for s, n in takes.items() if (less := n - pile.get(s, 0) - spare(town, s)) > 0)
    return Refusal(Why.SHORT, short=short) if short else None


def _out(town: Town, card: Card, trip: Trip) -> int | None:
    """Every stage that is left, as the economy will time each. None: it is worked by the hour."""
    state, seconds = state_of(town.economy, card.id), 0
    for stage in range(state.stage, max(card.stages or 1, state.stage + 1)):
        there = replace(town, economy=replace(town.economy, cards={**town.economy.cards, card.id: replace(state, stage=stage)}))
        one = parties.lasts_now(there, card, trip)
        if one is None:
            return None
        seconds += one
    return seconds


def _names(d: Desk, card: Card, could: tuple[PersonId, ...], now: parties.Party, takes: Mapping[StoreId, int]) -> Mapping[tuple[Named, str], str]:
    jobs = {c.card for c in (*now.cant, *now.missing) if c.card}
    out = {(Named.PERSON, str(p)): called(d, p, d.facts) for p in (*could, *(c.person for c in now.missing))}
    out |= {(Named.STORE, str(s)): d.words.own.get(f"item:{s}", "") for s in takes}
    out |= {(Named.KEEPS, str(job)): next(iter(d.texts(f"card:{job}")), "") for job in jobs}
    out |= {(Named.KEEPS, why.value): d.words.own.get(f"state:{why.value}", d.words.page.get(CANT, "")) for why in (*WHY.values(), Why.PARTY_SIZE)}
    return {key: word for key, word in out.items() if word}
