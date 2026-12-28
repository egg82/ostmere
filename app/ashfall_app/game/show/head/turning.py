"""The second at which a change of the jobs that is known to come first changes what moves a store (953): a rule's mark reached, a
round in hand over with Next or a rule behind it, a job with no room left, a load laid. Each is the engine's own second, and who
has the hands after it is what the engine's own steps give."""
from collections.abc import Iterable
from dataclasses import replace

from ....design.ids import PLAYER
from ....economy.cards import paces
from ....economy.hands.called import begins
from ....economy.hands.line_runs import bar_now, barless, begin_turns, left, length, rate_of, running, untapped
from ....economy.hands.mixes import latched, runs
from ....economy.hands.days import begun, one_off
from ....economy.hands.until import done_turns
from ....economy.limits.rooms import has_room
from ....economy.limits import rule_lines
from ....economy.loads.laying import can_lay, lay_turns, price
from ....economy.loads.lying import by_load, lies
from ....economy.settling import notch
from ....economy.settling.free import start_turns
from ....economy.settling.instant import Instant
from ....economy.settling.spans import reaches
from ....economy.shares import NONE
from ....economy.state import Day, Economy, TapRule
from ....economy.stores import Town, amount_in, cap, put
from ....engine.core.ids import CardId, StoreId
from ..desk import Desk

Hands = tuple[CardId | None, object]
"""The job in hand and the mix that runs."""


def turning(at: Instant) -> dict[StoreId, int]:
    """Of each store that such a change moves, the first second of one."""
    out = dict[StoreId, int]()
    for when, cards in (*_hands(at), *_stopped(at), *_laid(at)):
        for card in cards:
            if (work := at.town.plan.catalogue.cards[card].standing) is None:
                continue
            for store, _ in (*work.takes, *work.makes):
                out[store] = min(when, out.get(store, when))
    return out


def _second(at: Instant, store: StoreId, mark: int) -> int | None:
    """When the store crosses the mark at the rate of now, as `crossings` has it."""
    rate, now = at.table.rates.get(store, NONE), at.town.economy.time
    if not rate:
        return None
    found = reaches(rate, now, (mark if rate > 0 else mark - 1) - amount_in(at.town.economy, store))
    return found if found is not None and found > now else None


def _there(town: Town, store: StoreId, amount: int) -> Town:
    stores = {**town.economy.stores, store: put(amount, town.economy.time)}
    return replace(town, economy=replace(town.economy, stores=stores))


def _takes_over(town: Town) -> Hands:
    """Who has the hands once the engine has begun all it can."""
    for _ in range(4):
        if (economy := begins(town)) == town.economy:
            break
        town = replace(town, economy=economy)
    return town.economy.days.get(PLAYER, Day(None)).tap, runs(town, PLAYER).mix


def _freed(town: Town, last: bool) -> Economy:
    """As the round in hand is over. `last`: it was the last that its entry of Next asks for."""
    economy = town.economy
    card = economy.days[PLAYER].tap
    assert card is not None
    queue, n = economy.orders.queue, None
    if now := running(economy):
        n = now[0]
        queue = one_off(queue, n) if last else (*queue[:n], replace(now[1], done=0, of=0), *queue[n + 1:])
    elif bar_now(economy) is None and (n := begun(queue, card)) is not None:
        queue = one_off(queue, n)
    freed = barless(economy, card) if bar_now(economy) else untapped(economy)
    return replace(freed, orders=replace(freed.orders, queue=queue))


def _round(at: Instant) -> tuple[int | None, int | None]:
    """When the round in hand is over, and how long each one after it takes. Only a line has more of them."""
    town, now = at.town, at.town.economy.time
    tap = town.economy.days.get(PLAYER, Day(None)).tap
    if tap is None:
        return None, None
    bar = running(town.economy)
    entry = bar[1] if bar else bar_now(town.economy)
    if entry is None:
        return notch.ends_at(town, paces(town, at.table.hands)), None
    pace = rate_of(town, at.table.each, tap)
    whole = length(town, replace(entry, done=0, of=0))
    return reaches(pace, now, left(town, entry)), (reaches(pace, now, whole) or now) - now or None


def _hands(at: Instant) -> Iterable[tuple[int, tuple[CardId, ...]]]:
    """A change of who has the hands, and the jobs that it starts and stops. One that comes in the middle of a round acts at its end (SC75)."""
    town = at.town
    day = town.economy.days.get(PLAYER, Day(None))
    first, period = _round(at)
    tap = day.tap

    def acts(when: int) -> int:
        if first is None or when <= first:
            return first or when
        return when if period is None else first + -(-(when - first) // period) * period

    def over(of: Town, last: bool = False) -> Hands:
        return _takes_over(replace(of, economy=_freed(of, last)) if tap else of)

    def jobs(*hands: Hands) -> tuple[CardId, ...]:
        mixes = [job.id for _, mix in hands if mix for job in town.plan.catalogue.cards.values()
                 if job.standing and any(line.source == job.id for line in at.table.lines)]
        return (*(card for card, _ in hands if card), *mixes)

    was = (tap, runs(town, PLAYER).mix)
    now = running(town.economy)
    times = now[1].times if now else 1
    if first is not None:
        if (then := over(town, times == 1)) != was:
            yield first, jobs(was, then)
        elif times > 1 and period and (then := over(town, True)) != was:
            yield first + (times - 1) * period, jobs(was, then)
    stays = over(town)
    for store, mark in (*rule_lines.turns(town), *done_turns(town), *begin_turns(town), *start_turns(town)):
        if (when := _second(at, store, mark)) is None:
            continue
        there = _there(town, store, mark if at.table.rates[store] > 0 else mark - 1)
        latch = latched(there)[PLAYER]
        days = {**there.economy.days, PLAYER: replace(day, on=latch.on, and_on=latch.and_on)}
        if (then := over(replace(there, economy=replace(there.economy, days=days)))) != stays:
            yield acts(when), jobs(was, then)


def _stopped(at: Instant) -> Iterable[tuple[int, tuple[CardId, ...]]]:
    """A job whose stores are all full stops, whoever does it."""
    town, now = at.town, at.town.economy.time
    for source in dict.fromkeys(line.source for line in at.table.lines):
        card = town.plan.catalogue.cards.get(CardId(source))
        if card is None or card.standing is None or by_load(card):
            continue
        rising = {store: cap(town, store) for store, _ in card.standing.makes if amount_in(town.economy, store) < cap(town, store)}
        times = [_second(at, store, top) for store, top in rising.items()]
        if not times or None in times:
            continue
        full = town
        for store, top in rising.items():
            full = _there(full, store, top)
        if not has_room(full, card):
            yield max(t for t in times if t is not None and t > now), (card.id,)


def _laid(at: Instant) -> Iterable[tuple[int, tuple[CardId, ...]]]:
    """A rule or an entry lays its next load, beside whatever the hands do."""
    town = at.town
    asked = [rule.card for rule in town.economy.days.get(PLAYER, Day(None)).rules if isinstance(rule, TapRule)]
    cards = [card for name in dict.fromkeys(asked) if by_load(card := town.plan.catalogue.cards[name]) and not lies(town.economy.stores, card)]
    for store, mark in lay_turns(town):
        if (when := _second(at, store, mark)) is not None:
            yield when, tuple(card.id for card in cards if store in price(card) and can_lay(_there(town, store, mark), card))
