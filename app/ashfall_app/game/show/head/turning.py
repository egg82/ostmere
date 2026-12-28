"""The second at which a change of the jobs that is known to come first changes what moves a store (953): a rule's mark reached, a
round in hand over with Next or a rule behind it, a job with no room left, a load laid, a card paid for. Each is the engine's own
second, and what it changes is what the engine's own steps give. And the next second at which a need that slows everybody comes or
goes, or a stage is done that others than the player are on."""
from collections.abc import Iterable
from dataclasses import replace

from ....design.ids import PLAYER
from ....design.parts.town_needs import FiresOut, StoreEmpty
from ....economy.cards import asks, between, goes_now, is_open, lacking, paces, state_of
from ....economy.hands.called import begins, marks
from ....economy.hands.line_runs import bar_now, barless, left, length, rate_of, running, untapped
from ....economy.hands.mixes import latched, runs
from ....economy.hands.days import begun, one_off
from ....economy.limits.floors import spare
from ....economy.limits.levels import to_come
from ....economy.limits.rooms import has_room, running_now
from ....economy.loads.laying import can_lay, lay_turns, price
from ....economy.loads.lying import by_load, count_of, lies
from ....economy.needs.pool import pool_turns, rested_at
from ....economy.needs.town import fires_out, handed, on, turns, worked_out
from ....economy.plan import NIGHTFALL
from ....economy.settling import notch
from ....economy.settling.instant import Instant
from ....economy.settling.spans import moved, reaches
from ....economy.shares import NONE
from ....economy.state import Day, Economy, TapRule
from ....economy.stores import Town, amount_in, cap, put
from ....engine.core.ids import CardId, StoreId

Hands = tuple[CardId | None, object, object]
"""The job in hand, the mix that runs, and what slows the job."""


def turning(at: Instant) -> dict[StoreId, int]:
    """Of each store that such a change moves, the first second of one."""
    out = dict[StoreId, int]()
    for when, stores in (*_hands(at), *((when, _moved(at, cards)) for when, cards in (*_stopped(at), *_laid(at)))):
        for store in stores:
            out[store] = min(when, out.get(store, when))
    turn, lit = _light(at)
    for store in lit:
        out[store] = min(turn, out.get(store, turn))
    if (when := min((t for t in (*_needs(at), *_done(at)) if t is not None), default=None)) is not None:
        worked = {str(card) for cards in at.table.each.values() for card in cards}
        for line in at.table.lines:
            if line.source in worked:
                out[line.store] = min(when, out.get(line.store, when))
    return out


def _moved(at: Instant, cards: Iterable[CardId]) -> set[StoreId]:
    """The stores that each job takes of or makes, and what else it moves now: a yield of its kind goes by no list of the card's."""
    found = set(cards)
    out = {line.store for line in at.table.lines if line.source in found}
    for card in found:
        if work := at.town.plan.catalogue.cards[card].standing:
            out.update(store for store, _ in (*work.takes, *work.makes))
    return out


def _done(at: Instant) -> Iterable[int | None]:
    """When a stage that others than the player are on is done: their hands go to the other jobs, or a party comes home."""
    town, now = at.town, at.town.economy.time
    theirs = {card for who, cards in at.table.each.items() if who != PLAYER for card in cards}
    yield from (state.ends for state in town.economy.cards.values() if state.ends is not None and (state.trip or state.whole_day))
    yield from (reaches(pace, now, left) for card, (pace, left) in paces(town, at.table.hands).items() if card in theirs and left)


def _light(at: Instant) -> tuple[int, set[StoreId]]:
    """The next dusk or dawn, and the stores that something starts or stops to draw on or to bring to there: what runs on each side of
    it, as the engine settles the two halves of a day (settling/day.py)."""
    town = at.town
    now, dusk = town.economy.time, town.economy.dusk
    dark = now >= dusk
    other = replace(town, economy=replace(town.economy, dusk=now + 1 if dark else now))
    changed = set(running_now(town, at.workers)) ^ set(running_now(other, at.workers))
    return dusk + NIGHTFALL if dark else dusk, {store for use in changed for store, _ in (*use.takes, *use.makes)}


def _needs(at: Instant) -> Iterable[int | None]:
    """When a need that slows everybody comes or goes, at the rates of now (EN56): worked out, hunger, or a fire with nothing to burn."""
    town = at.town
    if not handed(town):
        return
    felt, marks = {need.id for need, _ in on(town)}, dict(turns(town))
    for (need, brought), gone in zip(worked_out(town), pool_turns(at), strict=True):
        back = rested_at(at, need, brought)
        yield back if need.id in felt else gone if back is None else None
    for need in town.plan.catalogue.town_needs:
        for entry in need.on:
            if not town.facts.holds(entry.when):
                continue
            match entry.brought:
                case StoreEmpty(store):
                    yield _second(at, store, marks.get(store, 1))
                case FiresOut(count, of) if fires_out(at.table, of) < count:
                    yield from (_burnt(at, line.store) for line in at.table.lines if line.source in of and line.want < 0 and line.gets)
                case _:
                    pass


def _burnt(at: Instant, store: StoreId) -> int | None:
    """When a fire that burns of the store has nothing: as it is at nothing, or with nothing there as the loads that bring to it end."""
    if amount_in(at.town.economy, store):
        return _second(at, store, 1)
    ends = [_load_end(at, CardId(line.source)) for line in at.table.lines if line.store == store and line.gets > 0]
    known = [end for end in ends if end is not None]
    return max(known) if known and len(known) == len(ends) else None


def _load_end(at: Instant, name: CardId) -> int | None:
    """When the load that lies on the job ends and no rule can lay the next."""
    town = at.town
    card = town.plan.catalogue.cards.get(name)
    if card is None or not by_load(card):
        return None
    ruled = any(isinstance(rule, TapRule) and rule.card == name for rule in town.economy.days.get(PLAYER, Day(None)).rules)
    if ruled and can_lay(_there(town, count_of(card), 0), card):
        return None
    return reaches(at.table.rates.get(count_of(card), NONE), town.economy.time, -lies(town.economy.stores, card))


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


def _latched(town: Town) -> Town:
    """With the player's rules on or let go as the amounts have them."""
    day = town.economy.days.get(PLAYER, Day(None))
    latch = latched(town).get(PLAYER, day)
    days = {**town.economy.days, PLAYER: replace(day, on=latch.on, and_on=latch.and_on)}
    return replace(town, economy=replace(town.economy, days=days))


def _by(at: Instant, when: int) -> Town:
    """The town with each store where the rates of now have it by then."""
    town = at.town
    for store, rate in at.table.rates.items():
        there = amount_in(town.economy, store) + moved(rate, at.town.economy.time, when)
        town = _there(town, store, max(0, min(there, at.caps[store])))
    return _latched(town)


def _last(town: Town) -> Town:
    """With one time left of the entry of Next that runs."""
    queue = town.economy.orders.queue
    assert (found := running(town.economy)) is not None
    n, entry = found
    orders = replace(town.economy.orders, queue=(*queue[:n], replace(entry, times=1), *queue[n + 1:]))
    return replace(town, economy=replace(town.economy, orders=orders))


def _takes_over(town: Town) -> Town:
    """As the engine has begun all it can."""
    for _ in range(8):
        if (economy := begins(town)) == town.economy:
            break
        town = replace(town, economy=economy)
    return town


def _who(town: Town) -> Hands:
    """Who has the hands, and at what pace: what slows a tap is fixed as it begins."""
    day = town.economy.days.get(PLAYER, Day(None))
    return day.tap, runs(town, PLAYER).mix, day.slowed and day.slowed[1]


def _paid(before: Town, after: Town) -> set[StoreId]:
    """What the engine's steps took: a card paid for, a load laid."""
    return {store for store in before.economy.stores if amount_in(after.economy, store) < amount_in(before.economy, store)}


def _prices(town: Town) -> Iterable[tuple[StoreId, int]]:
    """What a store crosses as a stage that lacks it can be paid for and starts by itself, as measures.Turn."""
    for card in town.order(town):
        if card.id in town.at_hand and is_open(town, card) and between(state_of(town.economy, card.id), card):
            if short := lacking(town, card):
                price, pile = asks(town, card, goes_now(town, card)), state_of(town.economy, card.id).pile
                yield from ((store, price[store] - pile.get(store, 0) + amount_in(town.economy, store) - spare(town, store)) for store in short)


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


def _hands(at: Instant) -> Iterable[tuple[int, set[StoreId]]]:
    """A change of who has the hands or of what is paid for, and the stores that it moves. One that comes in the middle of a round
    acts at its end (SC75)."""
    town = at.town
    day = town.economy.days.get(PLAYER, Day(None))
    first, period = _round(at)
    tap = day.tap

    def acts(when: int) -> int:
        if first is None or when <= first:
            return first or when
        return when if period is None else first + -(-(when - first) // period) * period

    def over(of: Town, last: bool = False) -> tuple[Hands, set[StoreId]]:
        freed = replace(of, economy=_freed(of, last)) if tap else of
        after = _takes_over(freed)
        return _who(after), _paid(freed, after)

    def stirred(*hands: Hands, paid: set[StoreId]) -> set[StoreId]:
        mixes = [job.id for _, mix, _ in hands if mix for job in town.plan.catalogue.cards.values()
                 if job.standing and any(line.source == job.id for line in at.table.lines)]
        return paid | _moved(at, (*(card for card, _, _ in hands if card), *mixes))

    was = _who(town)
    now = running(town.economy)
    times = now[1].times if now else 1
    if first is not None:
        then, paid = over(town, times == 1)
        if then != was or paid:
            yield first, stirred(was, then, paid=paid)
        elif times > 1 and period and (then := over(_last(_by(at, end := first + (times - 1) * period)), True)[0]) != was:
            yield end, stirred(was, then, paid=set())
    slows = {need.slows.state for need in town.plan.catalogue.needs if need.slows}
    for state, (when, _) in to_come(town, at.table).items():
        if tap and state in slows:   # what slows a tap is fixed as it begins: the next round has another pace
            yield acts(when), _moved(at, (tap,))
    stays, paid_now = over(town)
    for store, mark in (*marks(town), *_prices(town)):
        if (when := _second(at, store, mark)) is None:
            continue
        there = _there(town, store, mark if at.table.rates[store] > 0 else mark - 1)
        then, paid = over(_latched(there))
        if then != stays or paid - paid_now:
            yield acts(when), stirred(was, then, paid=paid - paid_now)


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
