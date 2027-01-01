"""A card that starts afresh (EN50, EN65): by the season, by the night, or as a condition comes to hold; and one that closes an
older card and takes its people on."""
from collections.abc import Mapping
from dataclasses import replace

from ..design.cards import Again, ByParty, Card, EachSeason
from ..design.conditions import Fact, Name
from ..engine.core.ids import CardId, StoreId
from .cards import base, set_now, state_of
from .stages import finished, players_start
from .state import CardState, Economy
from .stores import Town


def afresh(state: CardState) -> CardState:
    """From nothing, on its next try, with nobody sent. That it was first shown, and a setting that fell, stay."""
    return CardState(turns=state.turns + 1, first_shown=state.first_shown, fell=state.fell, holding=state.holding)


def _again(state: CardState, card: Card) -> CardState:
    """The same for a card that comes back by itself: what its open stage was given counts toward the first one (ruling 335). A job
    whose start is the player's and that wasn't done keeps that start (SC81)."""
    pile: dict[StoreId, int] = dict(state.pile)
    for store, n in state.paid.items() if state.work else ():
        pile[store] = pile.get(store, 0) + n
    return replace(afresh(state), tapped=state.tapped and players_start(card) and not finished(state, card), pile=pile, given=state.given + (state.work.start_value if state.work else 0))


def comes_due(state: CardState, card: Card) -> CardState:
    """Its time has come. Whoever is out on it finishes first."""
    if state.trip or state.ends is not None or state.held:
        return replace(state, due=True)
    return _again(state, card) if state.stage or state.work else state


def turned(town: Town, turn: bool, night: bool = True) -> tuple[Economy, tuple[Name, ...]]:
    """A card of the season that a `turn` brings, and at a dawn, the end of a `night`, one to be tried again each night."""
    season = town.facts.value((Fact.STATE, "season"))
    new: dict[CardId, CardState] = {}
    for card in town.plan.returning:
        state = state_of(town.economy, card.id)
        if isinstance(card.again, EachSeason):
            if turn and card.again.season == season:
                new[card.id] = comes_due(state, card)
        elif card.again is Again.NIGHT and night:
            if state.trip and state.trip.left_at < town.economy.time:
                new[card.id] = replace(state, due=True)
            elif finished(state, card) and town.facts.holds(card.when):
                new[card.id] = _again(state, card)
    return written(town.economy, new)


def returned(town: Town) -> tuple[Economy, tuple[Name, ...]]:
    """At any instant, after a finish's marks: those whose time came while somebody was out, and those whose condition has just
    come to hold."""
    new: dict[CardId, CardState] = {}
    for card in town.plan.returning:
        was = state = state_of(town.economy, card.id)
        if card.again is not None and not isinstance(card.again, Again | EachSeason):
            holding = town.facts.holds(card.again)
            if holding != state.holding:
                state = replace(state, holding=holding)
                state = comes_due(state, card) if holding else state
        if state.due and state.work is None and state.trip is None:
            state = replace(state, due=False)
            if card.again is not Again.NIGHT or town.facts.holds(card.when):
                state = _again(state, card)
        if state != was:
            new[card.id] = state
    return written(town.economy, new)


def taken_over(town: Town) -> tuple[Economy, tuple[Name, ...]]:
    """The people out on the older card go on with the newer one at once, or are home if no party goes on that. The older stands where it was."""
    for card in town.plan.takers:
        for when, older in card.takes_over:
            old, new = state_of(town.economy, older), state_of(town.economy, card.id)
            if old.trip and not new.trip and not finished(new, card) and town.facts.holds(when):
                home = replace(old, work=None, ends=None, whole_day=False, held=False, lit=False, trip=None, last_trip=old.trip)
                if not isinstance(card.doer, ByParty):
                    return written(town.economy, {older: home})
                went = replace(old.trip, left_at=town.economy.time, back_at=town.economy.time + base(card, town.facts), settings=set_now(card, town.facts))
                return written(town.economy, {older: home, card.id: replace(new, trip=went)})
    return town.economy, ()


def written(economy: Economy, new: Mapping[CardId, CardState]) -> tuple[Economy, tuple[Name, ...]]:
    changed = {card: state for card, state in new.items() if state != state_of(economy, card)}
    names = tuple((fact, str(card)) for card, state in changed.items() for fact in (Fact.BEGUN, Fact.STAGE, Fact.DONE, Fact.SENT, Fact.PARTY)
                  if _seen(state) != _seen(state_of(economy, card)))
    return (replace(economy, cards={**economy.cards, **changed}) if changed else economy), names


def left(before: Economy, after: Economy) -> tuple[Name, ...]:
    """Every name that somebody's leaving has changed."""
    gone = (card for card, state in after.cards.items() if state.trip != state_of(before, card).trip)
    return tuple((fact, str(card)) for card in gone for fact in (Fact.SENT, Fact.PARTY))


def _seen(state: CardState) -> tuple[object, ...]:
    return state.begun, state.stage, state.trip, state.last_trip
