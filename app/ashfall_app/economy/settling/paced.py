"""SC40: what a look hasn't reached, by the pace of what it saw."""
import math
from collections.abc import Callable, Mapping
from dataclasses import replace
from fractions import Fraction

from ...design.cards import Card
from ...design.conditions import Facts
from ...engine.core.ids import CardId, SkillId, StoreId
from ...engine.core.units import RATE_SCALE
from ..cards import Wait, asks, goes_now, paces, started, state_of, waits
from ..limits.floors import spare
from ..loop import Instant, Loop
from ..skills.tops import reach
from ..stages import under_way
from ..state import Economy
from ..steps import Forecast, Landing
from ..stores import NO_CAP, Town, amount_in
from .spans import reaches

type Then = Callable[[int, int], int | None]


def by_pace(began: Economy, at: Instant, facts: Facts, found: Forecast, levelled: Mapping[SkillId, int]) -> Forecast:
    """What hasn't landed, filled, run out or risen a level by `found.until`, where `at` stands, comes when what is left has moved at
    the pace it moved at since `began`. Such a time is later than `until`. Where nothing of it moved there is none. `facts` are
    those that `at` stands on, and `levelled` has when the look saw a skill reach its next level."""
    now, span = at.town.economy, found.until - began.time

    def then(left: int, moved: int) -> int | None:
        return found.until + math.ceil(Fraction(left * span, moved)) if moved > 0 else None

    fills, empties = dict(found.fills), dict(found.empties)
    averages = dict[StoreId, Fraction]()
    for store, room in at.caps.items():
        there = amount_in(now, store)
        moved = there - amount_in(began, store)
        if store in empties:
            continue
        if there and (out := then(there, -moved)) is not None:
            empties[store], averages[store] = out, Fraction(moved, span * RATE_SCALE)
        elif store not in fills and there < room < NO_CAP and (full := then(room - there, moved)) is not None:
            fills[store], averages[store] = full, Fraction(moved, span * RATE_SCALE)
    landings = tuple(x if x.at is not None else _lands(began, at, facts, x, found.until, then) for x in found.landings)
    return replace(found, landings=landings, fills=fills, empties=empties, levels=_levels(began, at, then, levelled), averages=averages)


def _levels(began: Economy, at: Instant, then: Then, levelled: Mapping[SkillId, int]) -> Mapping[SkillId, int]:
    out = dict(levelled)
    for skill, learned in began.skills.items():
        following = reach(learned, at.town.plan.catalogue.effects).next
        if following is None or skill in out:
            continue
        there = at.town.economy.skills[skill].work.start_value
        if (when := then(following - there, there - learned.work.start_value)) is not None:
            out[skill] = when
    return out


def _lands(began: Economy, at: Instant, facts: Facts, was: Landing, until: int, then: Then) -> Landing:
    """A job under way goes by its time or by the work done on it: by the day's pace, or by the hands on it now where it began within
    the day. One that waits for stores alone goes by the last of them to come, and then the time or the hands' work of its stage."""
    town, economy = at.town, at.town.economy
    card, state = town.plan.catalogue.cards[was.card], state_of(economy, was.card)
    if state.ends is not None and not state.held:
        return replace(was, at=state.ends) if state.ends > until else was
    if (pace := paces(town, at.table.hands).get(card.id)) is not None:
        earlier = state_of(began, card.id).work
        assert state.work is not None
        if earlier is None:
            return replace(was, at=reaches(pace[0], until, pace[1]))
        return replace(was, at=then(pace[1], state.work.start_value - earlier.start_value))
    if card.id not in town.at_hand or waits(town, card) != (Wait.PILE,):
        return was
    comes = list[tuple[bool, int, StoreId]]()
    for (name, store), wanted in at.wants.items():
        if name == card.id and (left := wanted - spare(town, store)) > 0:
            held = state.pile.get(store, 0) - state_of(began, name).pile.get(store, 0)
            when = then(left, amount_in(economy, store) - amount_in(began, store) + held)
            comes.append((when is None, when or left, store))
    if not comes:
        return was
    never, when, store = max(comes)
    takes = _takes(town, facts, card)
    return Landing(card.id, None if never or takes is None else when + takes, store)


def _takes(town: Town, facts: Facts, card: Card) -> int | None:
    """Seconds that the next stage takes once its price is there: its own time, or its work at what would be on it then, in a copy that
    has the price in its pile. None: nothing would be done on it."""
    economy, state, now = town.economy, state_of(town.economy, card.id), town.economy.time
    price = asks(town, card, goes_now(town, card))
    stocked = replace(economy, cards={**economy.cards, card.id: replace(state, pile={**state.pile, **price})})
    begun = started(replace(town, economy=stocked))
    state = state_of(begun, card.id)
    if not under_way(state):
        return None
    if state.ends is not None:
        return state.ends - now
    at = Loop(begun, town.plan.catalogue, facts).now()
    if (pace := paces(at.town, at.table.hands).get(CardId(card.id))) is None:
        return None
    hands, left = pace
    if not left:
        return 0
    done = reaches(hands, now, left)
    return None if done is None else done - now
