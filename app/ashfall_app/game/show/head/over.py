"""When a need is over, and when the player's hands leave a job for that, for the need its rule waits on or for a full store, if every rate stays
as it is (1008, SC75)."""
from dataclasses import replace
from fractions import Fraction

from ....design.ids import PLAYER, StateId
from ....design.cards import Card
from ....design.opening.needs import Need
from ....design.parts.town_needs import FiresOut, NeedOn, StoreEmpty, TownNeed, WorkedOut
from ....economy.hands.days import waits_of
from ....economy.hands.line_runs import full_at, running
from ....economy.hands.mixes import rule_holds, runs
from ....economy.hands.times import run_takes
from ....economy.limits.cellar import cap_at
from ....economy.limits.levels import to_come
from ....economy.limits.rooms import has_room, room_turns
from ....economy.needs.cures import opened
from ....economy.needs.pool import rested_at, worked_on
from ....economy.needs.town import on as town_needs_on, turns
from ....economy.settling.spans import reaches
from ....economy.shares import NONE
from ....economy.state import NeedIs, QueuedRun, TapRule
from ....economy.stores import amount_in, cap, put
from ....engine.core.ids import StoreId
from ..desk import Desk
from .store import before, fills_at, known_end, rate_ends


def need_over(d: Desk, need: Need | TownNeed, entry: NeedOn | None) -> int | None:
    """By the rule of a store's times (953). None: nobody can say."""
    if isinstance(need, TownNeed):
        assert entry is not None
        match entry.brought:
            case WorkedOut():
                jobs = worked_on(d.at)
                ends = known_end(d, d.at, (line for line in d.at.table.lines if line.source in jobs))
                return before(ends, rested_at(d.at, need, entry.brought))
            case StoreEmpty(store):
                return _holds(d, store, dict(turns(d.at.town))[store])
            case FiresOut():
                return None
    if need.told is None:
        return None
    found = to_come(d.at.town, d.at.table).get(need.told.state)
    return None if found is None else before(rate_ends(d, d.at, need.store), found[0])


def hands_leave(d: Desk, card: Card) -> int | None:
    """When the job that has the player's hands loses them before its bar is full: as the need that it meets is over, or the one
    that its rule waits on, or as no store that it makes has room. A store's mark never cuts a round (SC75). None: nothing says they leave."""
    town = d.at.town
    now = runs(town, PLAYER)
    if now.card != card.id:
        return None
    ends = [_no_room(d, card), _met(d, card)]
    if now.by is not None:
        ends.append(_ruled_until(d, card, now.by))
    return soonest(*ends)


def run_left(d: Desk, entry: QueuedRun) -> int | None:
    """What is left of all the rounds of a run of Next, in seconds: of the one under way at its own pace, as its tile has it. The round in which
    the need that the job meets is over ends with it (941). One that only has no room is not done then, and what is left of it stays. None while
    the player can't work, or the run has the hands and stands still."""
    town, takes, one = d.at.town, run_takes(d.at.town, entry), run_takes(d.at.town, replace(entry, times=1))
    if takes is None or one is None or (now := running(town.economy)) is None or now[1] is not entry:
        return takes
    if (ends := full_at(town, d.at.table.each)) is None:
        return None
    done, met = ends + takes - one, _met(d, town.plan.catalogue.cards[entry.card])
    if met is not None and met < done:
        done -= ends - met if met <= ends else int((ends - met) % Fraction(takes - one, entry.times - 1))
    return done - town.economy.time


def _met(d: Desk, card: Card) -> int | None:
    """When the need that the job meets is over."""
    return _state_over(d, StateId(card.standing.meets.need)) if card.standing and card.standing.meets else None


def _no_room(d: Desk, card: Card) -> int | None:
    """When every store that the job makes is full, and no build takes what is over (`has_room`). None: nothing says so."""
    town = d.at.town
    if not card.standing:
        return None
    tops = {store: cap(town, store) for store, _ in room_turns(town, card)}
    rising = {store: top for store, top in tops.items() if amount_in(town.economy, store) < top}
    times = {store: before(rate_ends(d, d.at, store), fills_at(d, store, d.at.table.rates.get(store, NONE))) for store in rising}
    known = [t for t in times.values() if t is not None]
    if not known or len(known) != len(times):
        return None
    stores = {**town.economy.stores, **{store: put(top, town.economy.time) for store, top in rising.items()}}
    if has_room(replace(town, economy=replace(town.economy, stores=stores)), card):
        return None
    last, now = max(known), town.economy.time
    # one that was full sooner is full no longer if its cap has risen since
    kept = all(cap_at(town, d.at.table, store, last) <= cap_at(town, d.at.table, store, times.get(store) or now) for store in tops)
    return last if kept else None


def _ruled_until(d: Desk, card: Card, by: int) -> int | None:
    """When the last need is over of the rules that hold for this job, one after another from the one that runs it. None: one of them stays,
    or waits on a store alone."""
    town, last = d.at.town, list[int]()
    day = town.economy.days[PLAYER]
    for n in range(by, len(day.rules)):
        if not rule_holds(town, day, n):
            continue
        rule = day.rules[n]
        if not isinstance(rule, TapRule) or rule.card != card.id:
            break
        if (end := soonest(*(_state_over(d, when.state) for when in waits_of(rule) if isinstance(when, NeedIs)))) is None:
            return None
        last.append(end)
    return max(last, default=None)


def soonest(*times: int | None) -> int | None:
    return min((t for t in times if t is not None), default=None)


def _state_over(d: Desk, state: StateId) -> int | None:
    need = dict(opened(d.at.town)).get(state)
    entry = next((entry for of, entry in town_needs_on(d.at.town) if of.id == state), None)
    if need is None or isinstance(need, TownNeed) and entry is None:
        return None
    return need_over(d, need, entry)


def _holds(d: Desk, store: StoreId, amount: int) -> int | None:
    """When the store comes to that amount, from either side."""
    rate = d.at.table.rates.get(store, NONE)
    return before(rate_ends(d, d.at, store), reaches(rate, d.at.town.economy.time, amount - amount_in(d.at.town.economy, store)))
