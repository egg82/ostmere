"""A card's life: it waits, a stage starts, is worked, finishes, and the next one waits. At one instant the order is: what fires
with a finish, a setting whose value has gone, the stages that can start, and then the next finish."""
from collections.abc import Callable, Mapping
from dataclasses import replace
from enum import Enum
from fractions import Fraction

from ..design.cards import ByParty, Card, EachSeason, Sets, SetTo
from ..design.conditions import Fact, Facts, Name, Value
from ..design.evaluate import first
from ..design.facts import KeptFacts
from ..design.ids import PLAYER, PersonId, StateId
from ..engine.core.ids import CardId
from ..engine.core.segments import Segment
from ..engine.core.units import QUANTITY_SCALE
from .changes import held, shift
from .mixes import has_share
from .stages import between, finished, goes, needs_met, own_days, price
from .state import CardState, Economy, Finished, Trip
from .stores import Town, amount_in, put, wanting

HOUR = 3600
DAY = 24 * HOUR


class Wait(Enum):
    """Why a card's next stage hasn't started."""

    LIGHT = "light"
    NEEDS = "needs"
    PILE = "pile"
    TAP = "tap"
    DAY = "day"
    """The player's day is on another card."""


def state_of(economy: Economy, card: CardId) -> CardState:
    return economy.cards.get(card, CardState())


def _short(town: Town, card: Card) -> bool:
    """The pile and what is in the store come to less than the price. A store always has room for the largest single price."""
    return any(c == card.id and n > amount_in(town.economy, store) for (c, store), n in wanting(town).items())


def _untapped(town: Town, card: Card) -> bool:
    return bool(own_days(card, town.facts)) and not state_of(town.economy, card.id).tapped


def _day_taken(town: Town, card: Card) -> bool:
    return bool(own_days(card, town.facts)) and bool(all_day(town))


WAITS: tuple[tuple[Wait, Callable[[Town, Card], bool]], ...] = (
    (Wait.LIGHT, lambda town, card: card.at_dawn),
    (Wait.NEEDS, lambda town, card: not needs_met(state_of(town.economy, card.id), card, town.facts)),
    (Wait.PILE, _short),
    (Wait.TAP, _untapped),
    (Wait.DAY, _day_taken),
)
"""The ONE list of what holds a stage back. The loop starts a stage when none of them holds, and the view prints those that do."""


def waits(town: Town, card: Card) -> tuple[Wait, ...]:
    """In the order of WAITS. Empty for a card that is closed, under way or finished, and for one that can start."""
    if not is_open(town, card) or not between(state_of(town.economy, card.id), card):
        return ()
    return tuple(why for why, holds in WAITS if holds(town, card))


def is_open(town: Town, card: Card) -> bool:
    """A job somebody has gone on isn't closed when its `when` stops holding."""
    state = state_of(town.economy, card.id)
    return goes(card) and not finished(state, card) and (state.trip is not None or town.facts.holds(card.when))


def all_day(town: Town) -> tuple[CardId, ...]:
    """Cards that have the player's whole share now (EN105)."""
    return tuple(c for c, s in town.economy.cards.items() if s.whole_day)


def started(town: Town) -> Economy:
    """Every stage that can start does, in the order of the catalogue. Each sees what the ones before it took."""
    for card in town.plan.jobs:
        if is_open(town, card) and between(state_of(town.economy, card.id), card) and not waits(town, card):
            town = replace(town, economy=_start(town, card))
    return town.economy


def _start(town: Town, card: Card) -> Economy:
    economy, facts, state = town.economy, town.facts, state_of(town.economy, card.id)
    trip = state.trip
    if isinstance(card.doer, ByParty) and trip is None:
        trip = _alone(town, card) if card.at_share else town.leaves(town, card)
        if trip is None:
            return economy
    settings = trip.settings if trip else set_now(card, facts)
    took = {store: int(n * QUANTITY_SCALE) for store, n in price(card, facts).items() if n}
    pile = {store: n - took.get(store, 0) for store, n in state.pile.items() if n > took.get(store, 0)}
    days = own_days(card, facts)
    lasts = int(days * DAY) if days else town.lasts(town, card, trip) if trip and not card.at_share else None
    once = card.stages is not None or not (took or lasts or first(card.work_hh, facts.holds))
    started = replace(state, work=Segment(economy.time, 0, 0), ends=None if lasts is None else economy.time + lasts, trip=trip, pile=pile,
                      settings=settings, whole_day=bool(days), next_party=() if once else state.next_party)
    stores = dict(economy.stores)
    for store, n in took.items():
        if (left := n - state.pile.get(store, 0)) > 0:
            stores[store] = put(amount_in(economy, store) - left, economy.time)
    return replace(economy, stores={s: stores[s] for s in sorted(stores)}, cards={**economy.cards, card.id: started})


def _alone(town: Town, card: Card) -> Trip | None:
    """The player begins once it has a share. `sent:` and the marks read who it was, as of any party."""
    now = town.economy.time
    return Trip((PLAYER,), (), now, now, set_now(card, town.facts)) if has_share(town, PLAYER, card.id) else None


def set_now(card: Card, facts: Facts) -> Mapping[StateId, Value]:
    """The card's settings, as a job, a trip or a stage reads them when it starts."""
    out: dict[StateId, Value] = {}
    for setting in card.settings:
        value = facts.value((Fact.STATE, setting.state))
        assert not isinstance(value, frozenset)
        out[setting.state] = value
    return out


def paces(town: Town, hands: Mapping[CardId, Fraction]) -> Mapping[CardId, tuple[Fraction, int]]:
    """Hands on each stage under way that is worked by the hour, and the hand-seconds it still wants."""
    out: dict[CardId, tuple[Fraction, int]] = {}
    for card, state in town.economy.cards.items():
        if state.work is not None and state.ends is None and is_open(town, town.plan.catalogue.cards[card]):
            whole = int((first(town.plan.catalogue.cards[card].work_hh, _as_set(town, state).holds) or Fraction(0)) * HOUR)
            out[card] = hands.get(card, Fraction(0)), max(0, whole - state.work.start_value)
    return out


def finish(town: Town, card: Card) -> tuple[Economy, Finished]:
    """The stage is done. What the card brings goes in at once. What else fires with it waits for the story's marks (`owed`)."""
    economy, state = town.economy, state_of(town.economy, card.id)
    last = card.stages is None or state.stage + 1 >= card.stages
    trip = replace(state.trip, back_at=economy.time) if state.trip and last else state.trip
    after = replace(state, stage=state.stage + 1, work=None, ends=None, whole_day=False, trip=None if last else trip,
                    last_trip=trip if last else state.last_trip, owed=last)
    town = replace(town, economy=replace(economy, cards={**economy.cards, card.id: after}))
    brought = {store: int(n * QUANTITY_SCALE) for store, n in card.brings.items()} if last else {}
    for store, n in brought.items():
        room = held(town, store).room
        town = replace(town, economy=shift(town, store, n if room is None else min(n, room)))
    return town.economy, Finished(card.id, state.stage + 1, economy.time, last, trip, None, state.settings, brought)


class _Over:
    def __init__(self, facts: Facts, over: Mapping[Name, Value | frozenset[str]]) -> None:
        self.facts, self.over = facts, over
        self.kept: dict[str, Value] = {}

    def value(self, name: Name) -> Value | frozenset[str]:
        return self.over[name] if name in self.over else self.facts.value(name)

    def busy(self, person: PersonId) -> CardId | None:
        return self.facts.busy(person)


def _over(town: Town, over: Mapping[Name, Value | frozenset[str]]) -> Facts:
    if not over:
        return town.facts
    catalogue = town.plan.catalogue
    rules = {str(s.id): s.rule for s in catalogue.states.values()
             if s.rule is not None and (s.fixed is None or not town.facts.holds(s.fixed))}
    return KeptFacts(rules, {b.id: b.when for b in catalogue.beats.values()}, _Over(town.facts, over))


def _as_set(town: Town, state: CardState) -> Facts:
    return _over(town, {(Fact.STATE, s): v for s, v in state.settings.items()})


def went(card: CardId, trip: Trip | None, settings: Mapping[StateId, Value]) -> Mapping[Name, Value | frozenset[str]]:
    """What a finished card's marks read in place of how things are: who went, and its settings as they were when it started
    (EN40). story.steps.card_done takes it."""
    over: dict[Name, Value | frozenset[str]] = {(Fact.STATE, s): v for s, v in settings.items()}
    if trip:
        over |= {(Fact.SENT, card): frozenset(str(p) for p in trip.people), (Fact.PARTY, card): len(trip.people)}
    return over


def as_it_went(town: Town, card: CardId, trip: Trip | None, settings: Mapping[StateId, Value]) -> Facts:
    """The same for the rates that fire with the card, after its marks."""
    return _over(town, went(card, trip, settings))


def withdrawn(town: Town) -> tuple[Economy, tuple[Sets, ...]]:
    """A setting whose value isn't offered now falls to the first that is, and the card says so until the player changes it (EN39)."""
    economy, sets = town.economy, list[Sets]()
    for card in town.plan.settable:
        state = state_of(economy, card.id)
        if finished(state, card) or not town.facts.holds(card.when):
            continue
        for setting in card.settings:
            now, offered = town.facts.value((Fact.STATE, setting.state)), first(setting.values, town.facts.holds)
            if now is not None and offered and now not in offered:
                sets.append({setting.state: SetTo(offered[0])})
                state = replace(state, fell=state.fell | {setting.state})
                economy = replace(economy, cards={**economy.cards, card.id: state})
    return economy, tuple(sets)


def chosen(economy: Economy, card: CardId, setting: StateId) -> Economy:
    """The player has set it, so it no longer stands where it fell."""
    state = state_of(economy, card)
    return replace(economy, cards={**economy.cards, card: replace(state, fell=state.fell - {setting})})


def send(economy: Economy, card: CardId, people: tuple[PersonId, ...]) -> Economy:
    """Who goes next. Nobody named takes off those who go again by themselves (EN38), or is the tap that starts a card."""
    state = state_of(economy, card)
    off = not people and (state.trip is not None or bool(state.next_party))
    state = replace(state, next_party=people, tapped=state.tapped or not people and not off)
    return replace(economy, cards={**economy.cards, card: state})


def come_back(town: Town) -> tuple[Economy, tuple[Name, ...]]:
    """At a turn: a finished card that this season brings starts afresh (EN65). One that isn't finished is still there."""
    cards, names = dict(town.economy.cards), list[Name]()
    season = town.facts.value((Fact.STATE, "season"))
    for card in town.plan.jobs:
        state = state_of(town.economy, card.id)
        if isinstance(card.again, EachSeason) and card.again.season == season and finished(state, card):
            cards[card.id] = afresh(state)
            names += [(fact, str(card.id)) for fact in (Fact.STAGE, Fact.DONE, Fact.SENT, Fact.PARTY)]
    return replace(town.economy, cards=cards), tuple(names)


def afresh(state: CardState) -> CardState:
    return CardState(turns=state.turns + 1, first_shown=state.first_shown)
