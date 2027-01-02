"""Between two instants: when the next one is, and what the steady rates have moved by then."""
import math
from dataclasses import replace

from ...engine.core.ids import CardId
from ...engine.core.units import QUANTITY_SCALE
from ..answered import RULES_TURN
from ..cardlife.same_stay import done_there, goes_on_with
from ..cards import paces
from ..hands.called import counted, marks, moving_turns
from ..hands.claims import left_now, worked
from ..hands.times import theirs_at, worked_at
from ..limits import cellar
from ..limits.floors import floor, gathers_from
from ..limits.pools import counted_by, pool_left, tallied
from ..measures import DUG, FULL, WEEK, Seen, digging, last_work, turns
from ..needs.pool import pool_at, pool_turns
from ..nights.sheets import clearing, clears_at
from ..shares import NONE
from ..skills.learning import practised, turns_at
from ..state import UNTOUCHED, Economy
from ..stores import amount_in, open_backings, put
from . import notch
from .instant import Instant, an_hour
from .spans import moved, reaches


def finishes_at(at: Instant) -> list[tuple[int, CardId]]:
    """When the stage under way of each card finishes at these rates. `steps.run` rolls for what comes of it."""
    economy = at.town.economy
    due = [(economy.time if goes_on_with(at.town, card) else state.ends, card) for card, state in economy.cards.items() if state.ends is not None and not state.held]
    due += [(economy.time, card) for card, state in economy.cards.items() if state.held and state.lit]
    for card, (hands, left) in paces(at.town, at.table.hands).items():
        when = reaches(hands, economy.time, left) if left else economy.time
        due += [(when, card)] if when is not None else []
    return due


def crossings(at: Instant) -> list[int]:
    """The same, but for the end of the bar of a line."""
    economy = at.town.economy
    out: list[int | None] = [economy.dusk, notch.ends_at(at.town, paces(at.town, at.table.hands))]
    marked = [*turns(Seen(at.town, at.table, at.full, at.workers, at.day, at.unread)), *marks(at.town)]
    out += [*cellar.turns(at.town, at.table), *moving_turns(at.town, at.table)]
    packed = cellar.left(at.town) is not None
    for store, rate in at.table.rates.items():
        there = amount_in(economy, store)
        lines = [*([] if packed and store in cellar.BOTH else [at.caps[store] + (there > at.caps[store])]), *([at.caps[store] - an_hour(at, store)] if store in economy.parted else []),
                 *(gathers_from(at.town, store) or ()), *(p.resume_at for p in economy.pauses if p.store == store), *(m for s, m in marked if s == store),
                 *(math.ceil(b.floor * QUANTITY_SCALE) + 1 for b in open_backings(at.town) if b.reserve == store)]
        out += [reaches(rate, economy.time, (mark if rate > 0 else mark - 1) - there) for mark in lines]
        out.append(reaches(rate, economy.time, min(there, floor(at.town, store)) - there))
    out += [reaches(rate, economy.time, at.wants[key]) for key, rate in at.table.piles.items()]
    out += [reaches(got, economy.time, left) for x in at.table.lines
            if (left := pool_left(at.town.plan, economy, at.town.facts, x.source)) and (got := counted_by(at.town.plan, x)) > 0]
    for (card, store), left in (*at.wants.items(), *at.lacks.items()):
        more = left + floor(at.town, store, at.town.plan.catalogue.cards[card]) - amount_in(economy, store)
        out.append(reaches(at.table.rates.get(store, NONE) + at.table.piles.get((card, store), NONE), economy.time, more))
    out += [reaches(hands, economy.time, left_now(economy, economy.claims[n])) for n, hands in at.owed.items()]
    out += [reaches(pace, economy.time, left) for pace, left in turns_at(at.town, at.table.each)]
    out += [*pool_turns(at), *clears_at(at.town), *done_there(at.town)]
    out += [since + WEEK for name, since in economy.tallies.items() if name.startswith(FULL)]
    return [when for when in out if when is not None and when > economy.time]


def after(at: Instant, to: int) -> Economy:
    economy = at.town.economy
    was = {s: amount_in(economy, s) for s in sorted({*economy.stores, *at.table.rates})}
    amounts = {s: there + moved(at.table.rates.get(s, NONE), economy.time, to) for s, there in was.items()}
    cellar.held_to(at.town, was, amounts, at.caps)
    tallies = tallied(at.town.plan, economy, at.town.facts, at.table.lines, to) | worked_at(at.town, at.table.each, to)
    tallies |= theirs_at(at.town, at.table.each, at.table.lines, to) | clearing(at.town, to)
    cards = dict(economy.cards)
    for (card, store), rate in at.table.piles.items():
        state = cards.get(card, UNTOUCHED)
        more = min(at.wants[card, store], moved(rate, economy.time, to))
        cards[card] = replace(state, pile={**state.pile, store: state.pile.get(store, 0) + more})
    for card, (hands, left) in paces(at.town, at.table.hands).items():
        state = cards[card]
        assert state.work is not None
        done = min(left, moved(hands, economy.time, to))
        cards[card] = replace(state, work=replace(state.work, start_value=state.work.start_value + done))
    claims = tuple(c for n, claim in enumerate(economy.claims) if (c := worked(claim, min(left_now(economy, claim), moved(at.owed.get(n, NONE), economy.time, to)), at.town.plan.awaiting, to)))
    if to > economy.time and digging(at.town.plan, at.table):
        tallies[DUG] = economy.dusk
    tallies = pool_at(at, tallies, to)
    now = counted(at.town, at.table.each, to)
    if RULES_TURN not in now.tallies:
        tallies.pop(RULES_TURN, None)
    return replace(now, time=to, stores={s: put(n, to) for s, n in amounts.items()}, cards=cards, claims=claims,
                   skills=practised(at.town, at.table.each, to), tallies=tallies, last_work=last_work(at, to))
