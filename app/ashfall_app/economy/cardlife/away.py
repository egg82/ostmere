"""The player off an unpick (EN96). Going home frees them at once, as does a change of way that closes the card. Marks that are
finished stay in `stage`. The one in progress keeps its price and its work, less what each half-day off the stone takes."""
from collections.abc import Callable, Mapping
from dataclasses import replace

from ...design.cards import ByParty, Card
from ...design.catalogue import Catalogue
from ...design.conditions import Fact, Name
from ...design.effects import CardTarget, Effect, Event, Measured, On, PersonTarget
from ...design.ids import StateId
from ...engine.core.ids import CardId
from ..again import written
from ..plan import NIGHTFALL
from ..state import CardState, Economy, Trip
from ..stores import Town, acts

HOUR = 3600
DAY = 24 * HOUR
HALF_DAY = Event("game:half_day_away")
UNPICKS = frozenset(CardId(c) for c in ("lift_long", "lift_short", "lens_lift", "row_lift", "copy_ewer", "copy_heron", "copy_fish", "copy_boy"))
"""The cards EN96 lets the player off (answer 349). No field in the sheets tells them from other work by the hour, which nobody
leaves halfway."""
NAMING = StateId("full_days")
"""While it holds no unpick loses anything. No field of the rate says so."""


def let_go(town: Town) -> tuple[Economy, tuple[Name, ...]]:
    """At any instant. A clock runs in `away_since` while a rate takes work, and what it has come to goes as the rate stops."""
    new: dict[CardId, CardState] = {}
    for ident in sorted(UNPICKS & town.economy.cards.keys()):
        card, state = town.plan.catalogue.cards[ident], town.economy.cards[ident]
        if state.trip and (_left_out(town, card, state.trip) or not town.facts.holds(card.when)):
            state = _freed(state)
        if state.given and state.work is None and _losing(town, ident):
            new[ident] = state if state.away_since is not None else replace(state, away_since=town.economy.time)
        else:
            new[ident] = replace(_settled(town, ident, state), away_since=None)
    return written(town.economy, new)


def night_away(town: Town, visited: bool) -> Economy:
    """At a dawn. A day on which the player never looked in is a day the game was closed, and doesn't count."""
    return _each(town, lambda ident, state: _settled(town, ident, state) if visited else _uncounted(town, state, town.economy.time - DAY))


def looked_in(town: Town) -> Economy:
    """The first visit after a night. The game was closed from the dawn until now."""
    return _each(town, lambda _, state: _uncounted(town, state, town.economy.dusk - NIGHTFALL))


def takes(catalogue: Catalogue, card: CardId) -> int:
    """Hand-seconds that a half-day off this card's stone takes, by every rate that says so."""
    return sum(-int(e.amount * HOUR) for e in _rates(catalogue, card) if not isinstance(e.amount, Measured))


def _rates(catalogue: Catalogue, card: CardId) -> list[Effect]:
    return [e for e in catalogue.effects.values() if e.on is On.HOURS and HALF_DAY in e.each and CardTarget(card) in e.reaches]


def _losing(town: Town, card: CardId) -> bool:
    return town.facts.value((Fact.STATE, NAMING)) is not True and any(acts(town, e) for e in _rates(town.plan.catalogue, card))


def _left_out(town: Town, card: Card, trip: Trip) -> bool:
    """The card leaves out everybody who is on it."""
    assert isinstance(card.doer, ByParty)
    out = {m.who.person for m in card.doer.leaves_out if isinstance(m.who, PersonTarget) and town.facts.holds(m.when)}
    return out.issuperset(trip.people)


def _freed(state: CardState) -> CardState:
    """What the mark took is in the pile, so that going on with it isn't paid for twice."""
    pile = dict(state.pile)
    for store, n in state.paid.items():
        pile[store] = pile.get(store, 0) + n
    return replace(state, trip=None, work=None, pile=pile, paid={}, given=state.work.start_value if state.work else state.given)


def _settled(town: Town, card: CardId, state: CardState) -> CardState:
    if state.away_since is None:
        return state
    halves = (town.economy.time - state.away_since) // NIGHTFALL
    return replace(state, given=max(0, state.given - halves * takes(town.plan.catalogue, card)), away_since=state.away_since + halves * NIGHTFALL)


def _uncounted(town: Town, state: CardState, closed_from: int) -> CardState:
    """The time since `closed_from` is as if it had never been."""
    if state.away_since is None:
        return state
    return replace(state, away_since=state.away_since + town.economy.time - max(state.away_since, closed_from))


def _each(town: Town, change: Callable[[CardId, CardState], CardState]) -> Economy:
    cards: Mapping[CardId, CardState] = {c: change(c, s) if s.away_since is not None else s for c, s in town.economy.cards.items()}
    return replace(town.economy, cards=cards)
