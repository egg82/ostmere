"""One store as the page has it (SC46): what changes it, what would take from it, what went out and what raids take."""
import math
from collections.abc import Iterable
from fractions import Fraction

from ....design.cards import ByParty
from ....design.conditions import Atom, Fact
from ....design.effects import CardTarget, Cause, PersonTarget
from ....design.ids import EffectId
from ....design.saying.words import digits
from ....economy.cards import state_of
from ....economy.limits.cellar import cap_at, cap_stands, full_at
from ....economy.limits.floors import floor
from ....economy.limits.pools import counted_by, pool_left
from ....economy.loads.laying import price
from ....economy.loads.lying import by_load, count_of, lies
from ....economy.loop import Instant
from ....economy.needs.cures import gives
from ....economy.needs.rules_over import live_taps
from ....economy.nights.post import leaving
from ....economy.nights.raids import coming
from ....economy.nights.weekly import on_order
from ....economy.plan import NIGHTFALL
from ....economy.settling.free import held
from ....economy.settling.lumps import by_loads
from ....economy.settling.spans import moved, reaches
from ....economy.shares import NONE, Line
from ....economy.stores import MEAT, NO_CAP, STRIPS, acts, amount_in, cap
from ....engine.core.ids import CardId, StoreId
from ....engine.core.segments import Segment
from ....engine.core.units import QUANTITY_SCALE, RATE_SCALE
from ...screen import StoreView
from ..desk import Desk
from .turning import turning


def _added_up(named: tuple[tuple[str | None, int], ...], whole: int) -> tuple[tuple[str | None, int], ...]:
    """What rounding leaves of the rate goes on the largest row, so that they add up to it."""
    rest = whole - sum(by for _, by in named)
    if not named:
        return named
    at = max(range(len(named)), key=lambda n: abs(named[n][1]))
    return tuple((source, by + rest if n == at else by) for n, (source, by) in enumerate(named))


def cause(d: Desk, source: str) -> str:
    """What a rate is shown as, so that the rates of one cause are one row. None for a person the player hasn't met, or a card
    they haven't seen."""
    effect = d.catalogue.effects.get(EffectId(source))
    named = effect.shown_as if effect else None
    match named:
        case Cause(word):
            return word if d.cause(word) else ""
        case PersonTarget(person):
            return person if person in d.met else ""
        case CardTarget(card=card):
            seen = any(c.id == card for c in d.cards) or d.facts.holds(Atom(Fact.DONE, card))
            return card if seen and d.texts(f"card:{card}") else ""
        case None:
            return ""


def _by_row(d: Desk, shown: set[CardId], rates: Iterable[tuple[str, Fraction]]) -> dict[str | None, Fraction]:
    """A card on screen is its own row, another source its cause's, and None is what has no name for the player."""
    of: dict[str | None, Fraction] = {}
    for source, by in rates:
        row = str(source) if source in shown else cause(d, str(source)) or None
        of[row] = of.get(row, Fraction(0)) + by
    return of


def _wants(d: Desk, store: StoreId, shown: set[CardId]) -> tuple[tuple[str | None, int], ...]:
    """Of an empty store that somebody goes short of, what each taker would take of it."""
    takes = [line for line in d.at.table.lines if line.store == store and line.want < 0]
    if all(line.gets <= line.want for line in takes):
        return ()
    of = _by_row(d, shown, ((line.source, line.want) for line in takes))
    return tuple((row, math.floor(by * RATE_SCALE)) for row, by in of.items())


def _ruled(d: Desk) -> set[CardId]:
    """The cards that a rule of the player's lays."""
    return {card for _, card in live_taps(d.at.town)}


def next_loads(d: Desk, at: Instant, store: StoreId) -> list[tuple[str, Fraction]]:
    """What a rule's loads take of it, at the pace of the one that lies there, which is what the next one took of it."""
    out = list[tuple[str, Fraction]]()
    for name in _ruled(d):
        card = d.catalogue.cards[name]
        if not by_load(card) or not card.standing or not lies(d.save.economy.stores, card) or store not in (takes := price(card)):
            continue
        pace = -at.table.rates.get(count_of(card), Fraction(0))
        out.append((str(name), pace * takes[store] / takes[card.standing.takes[0][0]]))
    return sorted(out)


def _out_by_loads(d: Desk, store: StoreId, there: int, own: Fraction) -> int | None:
    """When it is at nothing, where a rule's loads take of it and `own` is what else moves it. A load is laid whole or not at all (955),
    as the one before ends, so what doesn't fall by itself never goes under nothing. One that falls goes the last of the way by itself.
    One that stands still has less than a load left as the last one ends, and that is the time."""
    if own > 0:
        return None
    now, least = d.save.economy.time, floor(d.at.town, store)
    lays = list[tuple[int, int, int]]()   # when the next is laid, how long one lies, what it takes
    for name in _ruled(d):
        card = d.catalogue.cards[name]
        if not by_load(card) or not card.standing or store not in (takes := price(card)):
            continue
        rate, work = d.at.table.rates.get(count_of(card), NONE), takes[card.standing.takes[0][0]]
        end = reaches(rate, now, -lies(d.save.economy.stores, card))
        if end is not None and (again := reaches(rate, now, -work)) is not None:
            lays.append((end, again - now, takes[store]))
    done = None
    while lays:
        at, long, n = min(lays)
        lays.remove((at, long, n))
        if there + moved(own, now, at) - least >= n:   # one that is short now is never paid
            there, done = there - n, at + long
            lays.append((done, long, n))
    return reaches(own, now, -there) if own else done


def _carted(taken: list[tuple[str, Fraction]], there: int, rate: Fraction) -> list[tuple[str, Fraction]]:
    """What is taken of it a load at a time: by carts, as a day's share an hour (667, EN117), and by a rule's loads. Of an empty store
    no more than comes."""
    left, out = max(rate, Fraction(0)), list[tuple[str, Fraction]]()
    for source, by in taken:
        by = by if there else min(by, left)
        left -= by
        out.append((source, -by))
    return out


def _takers(d: Desk, store: StoreId, taken: Iterable[tuple[str, int]]) -> list[tuple[str, Fraction]]:
    """Who takes of it a load at a time, and each one's pace: the carts, then a rule's loads."""
    return [*((source, Fraction(n, 24 * QUANTITY_SCALE)) for source, n in taken), *next_loads(d, d.at, store)]


def _carts(d: Desk, store: StoreId) -> list[tuple[str, int]]:
    return [(str(source), n) for source, of, n in leaving(d.at.town) if of == store]


def lost_share(d: Desk, store: StoreId) -> Fraction:
    """How much of what a full store has no room for is lost. What loads take of it is made again, and only the rest goes to waste."""
    over = sum((line.want - line.gets for line in d.at.table.lines if line.store == store and line.want > line.gets), NONE)
    used = sum((by for _, by in _takers(d, store, _carts(d, store))), NONE)
    return max(over - used, NONE) / over if over else NONE


def rate_ends(d: Desk, at: Instant, store: StoreId, fills: bool = False) -> int | None:
    """The second at which what moves the store now is known to end, or to change with the jobs or a need. None: nothing says it does."""
    if (found := d.turning.get(id(at))) is None:
        found = d.turning[id(at)] = at, *turning(at)
    ends = (known_end(d, at, (line for line in at.table.lines if line.store == store)), (found[2] if fills else found[1]).get(store), _at_floor(at, store))
    return min((end for end in ends if end is not None), default=None)


def _at_floor(at: Instant, store: StoreId) -> int | None:
    """When it comes to what is kept of it: down, what draws on it stops there, and up, what had stopped draws again."""
    least, there = floor(at.town, store), amount_in(at.town.economy, store)
    if not least or there < least and not any(line.store == store and line.want < line.gets for line in at.table.lines):
        return None
    return reaches(at.table.rates.get(store, NONE), at.town.economy.time, least - there)


def known_end(d: Desk, at: Instant, lines: Iterable[Line]) -> int | None:
    """The second at which the first of `lines` is known to end: a load that lies runs out (a rule's next one is a change, 955), the heap
    that a card carries out of is gone, or a rate has moved all it ever will. None: nothing says one ends."""
    town, now = at.town, at.town.economy.time
    ends = list[int]()
    for line in lines:
        if not line.want:
            continue
        card, end = d.catalogue.cards.get(CardId(line.source)), None
        if card and by_load(card):
            end = reaches(at.table.rates.get(count_of(card), NONE), now, -lies(town.economy.stores, card))
        elif card and card.standing and (heap := card.standing.out_of):
            end = reaches(at.table.rates.get(heap, NONE), now, -amount_in(town.economy, heap))
        elif (left := pool_left(town.plan, town.economy, town.facts, line.source)) and (got := counted_by(town.plan, line)) > 0:
            end = reaches(got, now, left)
        if end is not None:
            ends.append(end)
    return min(ends, default=None)


def before(ends: int | None, when: int | None) -> int | None:
    """`when`, if a store is there before its rate ends: else it isn't true and isn't said (953). Of its times and of its goals."""
    return when if ends is None or when is None or when <= ends else None


def _times(d: Desk, store: StoreId, there: int, top: int | None, rate: Fraction, total: Fraction,
           load: int) -> tuple[int | None, int | None]:
    """When it is full and when it is at nothing. `total` has the day's share of the loads in it, and is the way the store goes. One that
    is taken of in loads goes by them (707): a cart leaves as each dawn ends. A taker that can't work takes nothing."""
    now = d.save.economy.time
    over = top is not None and there > top
    if load or over:
        past = rate if over else Fraction(0)
        if top is not None and there >= top:   # it is made again as soon as there is room
            rate = sum((line.want if line.want > 0 else line.gets for line in d.at.table.lines
                        if line.store == store and (line.source, store) not in d.at.table.piles), Fraction(0))   # a build takes only the rest
        fills, empties = by_loads(rate, now, there, top, floor(d.at.town, store), load, d.save.economy.dusk + NIGHTFALL, past)
        if total <= 0:
            return None, empties
        return (_under_cap(d, store, fills), None) if fills is not None else (None, empties)
    return (None if top is None or top <= there or total <= 0 else fills_at(d, store, total),
            None if total >= 0 or there == 0 else reaches(total, now, -there))


def fills_at(d: Desk, store: StoreId, rate: Fraction) -> int | None:
    """When the store is at its cap. One that shares a cellar comes down as the other rises, whose rate has to hold till then. One that
    goes up is not said: the other falls by draws that can stop before."""
    town = d.at.town
    if (full := full_at(town, d.at.table, store, rate)) is None or cap_stands(town, d.at.table, store, full):
        return full
    if cap_at(town, d.at.table, store, full) > cap(town, store):
        return None
    return before(rate_ends(d, d.at, STRIPS if store == MEAT else MEAT), full)


def _under_cap(d: Desk, store: StoreId, full: int | None) -> int | None:
    """`full` by loads, if the cap it was worked out from is still the store's then."""
    return full if full is None or cap_stands(d.at.town, d.at.table, store, full) else None


def store_view(d: Desk, store: StoreId) -> StoreView:
    economy, shown = d.save.economy, {c.id for c in d.cards}
    held_now, top = economy.stores.get(store), _limit(d, store)
    # a full store that loads take of is filled again as they do
    back = 1 - lost_share(d, store) if held_now and held_now.start_value == top else NONE
    lines = [(line.source, line.gets + back * max(line.want - line.gets, NONE)) for line in d.at.table.lines if line.store == store]
    lines = [(source, gets) for source, gets in lines if gets]
    seg, new, rated = economy.stores.get(store), store not in d.real.page.looked.stores, store not in d.words.claims
    rate = d.at.table.rates.get(store, Fraction(0))
    taken = _carts(d, store)
    carts = _carted(_takers(d, store, taken), seg.start_value if seg else 0, rate)
    ordered = [(str(source), n / (7 * 24)) for source, of, n in on_order(d.at.town) if of == store]
    filled = sum((gets for _, gets in lines), NONE) - sum((line.gets for line in d.at.table.lines if line.store == store), NONE)
    total = rate + filled + sum(by for _, by in (*carts, *ordered))
    of = _by_row(d, shown, (*lines, *((source, by) for source, by in (*carts, *ordered) if by)))
    rest = math.floor(of.pop(None, Fraction(0)) * RATE_SCALE)
    named = (*((source, math.floor(by * RATE_SCALE)) for source, by in of.items()), *(((None, rest),) if rest else ()))
    # what goes on, is brought or is paid; a party is a trip
    makes = tuple(card.id for card in d.cards
                  if not isinstance(card.doer, ByParty) and gives(card, store, d.facts.holds, state_of(economy, card.id).stage))
    if seg is None and not d.first_day:   # past the opening nobody has counted it (SC47)
        return StoreView(store, None, None, _limit(d, store), (), makes, (), None, None, new, rated=rated)
    seg = seg or Segment(economy.time, 0, 0, None)
    if not rated:
        return StoreView(store, None, Segment(economy.time, seg.start_value, 0, None), _limit(d, store), (), makes, (), None, None, new,
                         rated=rated)
    there = seg.start_value
    whole, summed = math.floor(rate * RATE_SCALE), math.floor(total * RATE_SCALE)
    named = _added_up(named, summed)
    laid = sum((by for _, by in carts[len(taken):]), Fraction(0))   # not a cart: it goes by no dawn
    fills, empties = _times(d, store, there, top, rate + laid, total, sum(n for _, n in taken))
    ends = rate_ends(d, d.at, store)
    # a time goes the way of the figure beside it, and none stands beside 0 (956)
    fills, empties = before(rate_ends(d, d.at, store, True), fills if summed > 0 else None), before(ends, empties if summed < 0 else None)
    if laid and summed < 0:   # the loads' steady pace (`laid`) is not how they take it
        if not taken:
            empties = before(ends, _out_by_loads(d, store, there, total - laid))
        elif total >= laid:
            empties = None
    least, out = floor(d.at.town, store), reaches(rate, economy.time, -there)   # what draws on it stops at the least, so it is never at nothing
    empties = None if least else out if empties is None and summed < 0 and out == ends else empties
    # what counts down from past the room, or to what is kept, is read again as it gets there
    room = top if top is not None and there > top else least if there > least else 0
    limit = None if not whole else max(top, there) if whole > 0 and top is not None else room if whole < 0 else None
    return StoreView(store, None, Segment(economy.time, there, whole, limit), top, named, makes, (),
                     fills, empties, new,
                     wants=_wants(d, store, shown) if not there else (), carted=summed - whole,
                     held=tuple((card, n) for card, of, n in held(d.at.town) if of == store), rate_until=ends)


def _limit(d: Desk, store: StoreId) -> int | None:
    """The engine holds a store with no limit to NO_CAP, and the page is told it has none. One that never held anything is in no table."""
    top = d.at.caps[store] if store in d.at.caps else cap(d.at.town, store)
    return None if top == NO_CAP else top


def kept_said(d: Desk, store: StoreId) -> str | None:
    """What is kept of it, while a floor that has words for that holds (1303)."""
    for least in d.at.town.plan.floors.get(store, ()):
        if isinstance(least.shown_as, Cause) and isinstance(least.amount, Fraction) and acts(d.at.town, least):
            return d.cause(least.shown_as.word).replace("{n}", digits(least.amount)) or None
    return None


def raid_said(d: Desk, store: StoreId) -> str | None:
    """Only once a raid has been told (600.1). Nothing while tonight's would take none of the strips: the words have a number to
    give, and none of it would read as raids that cost nothing."""
    if store != STRIPS or not d.save.story.raid_turns or (found := coming(d.at.town)) is None:
        return None
    nights, lost = found
    if not (n := lost.get(store, 0) // QUANTITY_SCALE):
        return None
    words = d.words.own.get("state:wolves_every")
    return None if words is None else words.replace("{d}", digits(nights)).replace("{n}", str(n))
