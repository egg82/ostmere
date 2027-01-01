"""A card's life: it waits, a stage starts, is worked, finishes, and the next one waits. At one instant the order is: what fires
with a finish, a setting whose value has gone, the stages that can start, and then the next finish."""
from collections.abc import Callable, Mapping
from dataclasses import replace
from enum import Enum
from fractions import Fraction

from ..design.cards import Again, ByParty, Card, Sets, SetTo
from ..design.conditions import Fact, Facts, Value
from ..design.evaluate import first
from ..design.effects import PersonTarget, StateTarget
from ..design.ids import PLAYER, PersonId, StateId
from ..design.parts.worked_out import left_at
from ..engine.core.ids import CardId, StoreId
from ..engine.core.segments import Segment
from ..engine.core.units import QUANTITY_SCALE, RATE_SCALE
from .cardlife.comes_round import not_yet
from .cardlife.odds import odds_now, parts
from .changes import admitted, ends, shift
from .fires import between_loads, taken_along
from .food import fed, noted, spared
from .hands.by_share import by_share
from .hands.days import credited
from .hands.mixes import has_share
from .nights.lamps import NIGHT_FACE, SHUT, face_shuts
from .nights.sheets import to_set
from .placing import turns
from .limits.runs import spent_on
from .settling.once import once
from .stages import between, by_level, finished, goes, had_them, held_word, needs_met, next_goers, own_days, passes_in, players_start, runs_by_tap, sent_by_next, started_once, takes_hands, takes_to_begin, taps
from .state import UNTOUCHED, CardState, Day, Economy, Finished, Trip
from .limits.floors import spare
from .needs.cures import idle_need
from .skills.learning import came_back, drilled
from .skills.tops import faster
from .stores import Town, amount_in, put, shut
from .went import as_set, back_home, before_marks, kept_home

HOUR = 3600
DAY = 24 * HOUR


class Wait(Enum):
    """Why a card's next stage hasn't started."""

    LIGHT = "light"
    HEAT = "heat"
    """The forge has only its lesser need."""
    NEEDS = "needs"
    PILE = "pile"
    TAP = "tap"
    PARTY = "party"
    """Nobody has been sent, too few can go, or somebody picked can't (cardlife/parties.py, `party_now`)."""
    DAY = "day"
    """The player's day is on another card."""
    DAYS = "days"
    """It goes by itself, and not yet (EN89, EN90)."""
    NOTHING = "nothing"
    """As the card is set, nothing can come of it for whoever would go."""
    HELD = "held"
    """A flag holds it back (`waits` of states.jsonl)."""
    UNFELT = "unfelt"
    """It is for a need alone that nobody can have now (needs/cures.py)."""


def state_of(economy: Economy, card: CardId) -> CardState:
    return economy.cards.get(card, UNTOUCHED)


def asks(town: Town, card: Card, trip: Trip | None) -> Mapping[StoreId, int]:
    """What starting takes, from the pile and then the store: the stage's price, and food for those who leave with it."""
    out = {store: int(n * QUANTITY_SCALE) for store, n in town.takes(town, card).items() if n}
    if state_of(town.economy, card.id).trip is None:
        out = spared(town, card.id, fed(town, card, trip, out) if trip else out)
    return {store: n for store, n in out.items() if n}


@once
def goes_now(town: Town, card: Card) -> Trip | None:
    """The party that is out on it, or would leave as its next stage starts. None: nobody would."""
    if (trip := state_of(town.economy, card.id).trip) or not isinstance(card.doer, ByParty) or card.at_dawn:
        return trip
    return _alone(town, card) if card.at_share else town.leaves(town, card)


def lacking(town: Town, card: Card) -> tuple[StoreId, ...]:
    """The stores where the pile and what is there come to less than that. A store always has room for the largest single price."""
    pile = state_of(town.economy, card.id).pile
    return tuple(store for store, n in asks(town, card, goes_now(town, card)).items() if n - pile.get(store, 0) > spare(town, store))


def _untapped(town: Town, card: Card) -> bool:
    return (taps(card, town.facts) or takes_to_begin(card) or sent_by_next(town.economy, card)) and not state_of(town.economy, card.id).tapped and not by_share(town, card)


def _day_taken(town: Town, card: Card) -> bool:
    return bool(own_days(card, town.facts)) and bool(all_day(town))


def _nobody_goes(town: Town, card: Card) -> bool:
    return isinstance(card.doer, ByParty) and not card.at_dawn and not card.at_share and goes_now(town, card) is None


def _comes_to_nothing(town: Town, card: Card) -> bool:
    if not card.outcomes or state_of(town.economy, card.id).trip:
        return False
    trip = goes_now(town, card)
    if trip is None and isinstance(card.doer, ByParty):
        return False
    return not odds_now(town, card, trip.people if trip else (), trip.settings if trip else set_now(card, town.facts)).chances


WAITS: tuple[tuple[Wait, Callable[[Town, Card], bool]], ...] = (
    (Wait.HELD, lambda town, card: held_word(town.plan.catalogue, town.facts, card.id) is not None),
    (Wait.UNFELT, lambda town, card: idle_need(town, card) is not None),
    (Wait.LIGHT, lambda town, card: card.at_dawn and not state_of(town.economy, card.id).lit),
    (Wait.HEAT, lambda town, card: card.full_heat and town.lesser_heat(town)),
    (Wait.NEEDS, lambda town, card: not needs_met(state_of(town.economy, card.id), card, town.facts) and not had_them(town.plan.catalogue, town.facts, card)),
    (Wait.DAYS, lambda town, card: not_yet(town.economy, town.plan.catalogue, card)),
    (Wait.PILE, lambda town, card: bool(lacking(town, card))),
    (Wait.TAP, _untapped),
    (Wait.PARTY, _nobody_goes),
    (Wait.DAY, _day_taken),
    (Wait.NOTHING, _comes_to_nothing),
)
"""The ONE list of what holds a stage back. The loop starts a stage when none of them holds, and the view prints those that do."""


@once
def waits(town: Town, card: Card) -> tuple[Wait, ...]:
    """In the order of WAITS. Empty for a card that is closed, under way or finished, and for one that can start."""
    if not is_open(town, card) or not between(state_of(town.economy, card.id), card):
        return ()
    return tuple(why for why, holds in WAITS if holds(town, card))


def is_open(town: Town, card: Card) -> bool:
    """A job somebody has gone on isn't closed when its `when` stops holding."""
    state = state_of(town.economy, card.id)
    return (state.trip is not None or town.facts.holds(card.when)) and goes(card) and not finished(state, card) and not shut(town, card)


def all_day(town: Town) -> tuple[CardId, ...]:
    """Cards that have the player's whole share now (EN105)."""
    return tuple(c for c, s in town.economy.cards.items() if s.whole_day)


def started(town: Town) -> Economy:
    """Every stage that can start does, in the order they pay. Each sees what the ones before it took."""
    at_hand = town.at_hand
    for card in town.order(town):
        if card.id in at_hand and is_open(town, card) and between(state_of(town.economy, card.id), card) and not any(holds(town, card) for _, holds in WAITS):
            before = state_of(town.economy, card.id).trip
            town = replace(town, economy=start(town, card))
            if before is None and (trip := state_of(town.economy, card.id).trip):
                town = replace(town, economy=taken_along(town, card, trip))
    return town.economy


def start(town: Town, card: Card) -> Economy:
    """The stage starts, which nothing holds back."""
    economy, facts, state = town.economy, town.facts, state_of(town.economy, card.id)
    trip = goes_now(town, card)
    if isinstance(card.doer, ByParty) and trip is None and not card.at_dawn:
        return economy
    settings = trip.settings if trip else set_now(card, facts)
    took = asks(town, card, trip)
    pile = {store: n - took.get(store, 0) for store, n in state.pile.items() if n > took.get(store, 0)}
    days = own_days(card, facts)
    lasts = passes_in(card, facts) if card.passes and not by_level(card) else int(days * DAY) if days else town.lasts(town, card, trip) if trip and not card.at_share else None
    once = card.stages is not None or not (took or lasts or card.work(facts.holds))
    people = trip.people if trip else ()
    chances = state.chances if state.trip or not card.outcomes else parts(odds_now(town, card, people, settings))
    started = replace(state, tapped=state.tapped or players_start(card), chances=chances, work=Segment(economy.time, state.given, 0), given=0, paid=took, ends=None if lasts is None else economy.time + lasts, trip=trip, pile=pile,
                      pays=frozenset(e.id for e, _ in card.pays if facts.holds(e.when)) if card.passes else None,
                      settings=settings, whole_day=bool(days), next_party=() if once else state.next_party)
    if takes_hands(card, facts) and state.tapped and not started_once(card):
        economy = replace(economy, days={**economy.days, PLAYER: replace(economy.days.get(PLAYER, Day(None)), tap=card.id)})
    stores = dict(economy.stores)
    for store, n in took.items():
        if (left := n - state.pile.get(store, 0)) > 0:
            stores[store] = put(amount_in(economy, store) - left, economy.time)
    return turns.begun(town, card, spent_on(town, card.id, took, replace(economy, stores={s: stores[s] for s in sorted(stores)}, cards={**economy.cards, card.id: started})))


def left_out(town: Town, card: Card, people: tuple[PersonId, ...]) -> bool:
    """The card leaves out every one of these now."""
    return leaves_out(town, card).issuperset(people)


@once
def leaves_out(town: Town, card: Card) -> frozenset[PersonId]:
    """Whoever the card or a state that keeps people off every walk names now (EN106)."""
    assert isinstance(card.doer, ByParty)
    holding = [m.who for m in card.doer.leaves_out if town.facts.holds(m.when)]
    named = [w.person if isinstance(w, PersonTarget) else town.facts.value((Fact.STATE, w.state)) for w in holding if isinstance(w, PersonTarget | StateTarget)]
    return frozenset(PersonId(p) for p in named if isinstance(p, str)) | kept_home(town, card.id)


def _alone(town: Town, card: Card) -> Trip | None:
    """The player begins once it has a share. `sent:` and the marks read who it was, as of any party."""
    now = town.economy.time
    return Trip((PLAYER,), (), now, now, set_now(card, town.facts)) if has_share(town, PLAYER, card.id) and not left_out(town, card, (PLAYER,)) else None


def set_now(card: Card, facts: Facts) -> Mapping[StateId, Value]:
    """The card's settings, as a job, a trip or a stage reads them when it starts."""
    out: dict[StateId, Value] = {}
    for setting in card.settings:
        value = facts.value(left_at(setting.state))
        assert not isinstance(value, frozenset)
        out[setting.state] = value
    return out


def base(card: Card, facts: Facts) -> int:
    """Seconds the whole card takes by its `hours_out`, before any rate on that time."""
    return (first(card.hours_out or (), facts.holds) or 0) * HOUR


def work_of(town: Town, card: Card) -> int:
    """The work of the stage that it is on or that comes next, in thousandths of a hand-second."""
    state = state_of(town.economy, card.id)
    facts = town.facts if state.work is None else as_set(town, state)
    return int((card.work(facts.holds) or Fraction(0)) * HOUR) * RATE_SCALE


def paces(town: Town, hands: Mapping[CardId, Fraction]) -> Mapping[CardId, tuple[Fraction, int]]:
    """Hands on each stage under way that is worked by the hour, and the thousandths of a hand-second it still wants. One that passes at its skill's
    pace goes on as if one pair of hands were on it."""
    out: dict[CardId, tuple[Fraction, int]] = {}
    for card, state in town.economy.cards.items():
        if state.work is not None and state.ends is None and not state.held and is_open(town, town.plan.catalogue.cards[card]):
            whole = work_of(town, town.plan.catalogue.cards[card])
            quicker = faster(town.plan.catalogue.cards[card], town.facts, town.economy.skills, town.plan.catalogue.effects, town.plan.paced)
            out[card] = (Fraction(1) if by_level(town.plan.catalogue.cards[card]) else hands.get(card, Fraction(0))) * quicker, max(0, whole - state.work.start_value)
    return out


def finish(town: Town, card: Card) -> tuple[Economy, Finished]:
    """The stage is done. What the card brings goes in at once. What else fires with it waits for the story's marks (`owed`)."""
    state = state_of(town.economy, card.id)
    economy = came_back(town, card, state.trip, card.work(as_set(town, state).holds) or Fraction(0)) if state.ends is not None else town.economy
    last, stage = ends(replace(town, economy=economy), card, state.stage + 1)
    economy = drilled(replace(town, economy=economy), card, state.trip) if last else economy
    economy = noted(replace(town, economy=economy), card, lambda: state.paid) if last else economy
    economy = back_home(economy, (*state.trip.people, *state.trip.along)) if last and state.trip and not card.at_share else economy
    home = card.home_between and not last and state.trip is not None
    economy = back_home(economy, (*state.trip.people, *state.trip.along)) if home and state.trip else economy
    trip = replace(state.trip, back_at=economy.time) if state.trip and (last or home) else state.trip
    after = replace(state, stage=stage, work=None, ends=None, whole_day=False, paid={}, pays=None, lit=False, held=False, tapped=state.tapped and card.again is not Again.TAP and not runs_by_tap(card), before=before_marks(town, card.id) if last else {}, trip=None if last or home else trip,
                    last_trip=trip if last or home else state.last_trip, next_party=trip.people if home and trip else next_goers(card, state) if last else state.next_party, owed=last or between_loads(town, card, stage))
    if (day := economy.days.get(PLAYER, Day(None))).tap == card.id:
        economy = replace(economy, days={**economy.days, PLAYER: replace(day, tap=None if started_once(card) else day.tap, step=None)}, orders=replace(economy.orders, queue=credited(economy.orders.queue, day, card.id)) if state.tapped else economy.orders)
    town = replace(town, economy=replace(economy, cards={**economy.cards, card.id: after}))
    brought = {store: int(n * QUANTITY_SCALE) for store, n in card.brings.items()} if last else {}
    for store, n in brought.items():
        town = replace(town, economy=shift(town, store, admitted(town, store, n, card.comes_again)))
    return town.economy, Finished(card.id, stage, economy.time, last, trip, None, state.settings, brought, state.pays)


def withdrawn(town: Town) -> tuple[Economy, tuple[Sets, ...]]:
    """What the economy has to tell the story before anything else moves: what `to_set` has, and a setting whose value isn't
    offered now, which falls to the first that is. The card says so until the player changes it (EN39)."""
    economy, healed = to_set(town)
    sets = list(healed)
    for card in town.plan.settable:
        state = state_of(economy, card.id)
        if finished(state, card) or not town.facts.holds(card.when):
            continue
        for setting in card.settings:
            now, offered = town.facts.value(left_at(setting.state)), first(setting.values, town.facts.holds)
            if setting.state == NIGHT_FACE and face_shuts(replace(town, economy=economy)):
                offered = (SHUT,)
            if now is not None and offered and now not in offered:
                sets.append({setting.state: SetTo(offered[0])})
                state = replace(state, fell=state.fell | {setting.state})
                economy = replace(economy, cards={**economy.cards, card.id: state})
    return economy, tuple(sets)


def chosen(economy: Economy, card: CardId, setting: StateId) -> Economy:
    """The player has set it, so it no longer stands where it fell."""
    state = state_of(economy, card)
    return replace(economy, cards={**economy.cards, card: replace(state, fell=state.fell - {setting})})


def send(economy: Economy, card: CardId, people: tuple[PersonId, ...], stops: bool = False) -> Economy:
    """Who goes next. Nobody named starts a card that was stopped, stops an unlimited one (`stops`), takes off those who were named
    (EN38), or is the tap that starts a card."""
    state = state_of(economy, card)
    off = not people and state.next_party is not None and (stops or state.trip is not None or bool(state.next_party))
    state = replace(state, next_party=None if off and stops else people, tapped=state.tapped or not people and not off)
    return replace(economy, cards={**economy.cards, card: state})


def light(town: Town) -> Economy:
    """The first visit after a night: every open card that waits for one is let go (`lands: light`)."""
    lit = {c.id: replace(state_of(town.economy, c.id), lit=True) for c in town.plan.jobs if c.at_dawn and is_open(town, c)}
    return replace(town.economy, cards={**town.economy.cards, **lit}) if lit else town.economy
