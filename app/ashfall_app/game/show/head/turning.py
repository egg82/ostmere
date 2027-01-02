"""The second at which a known change of the player's own job first changes what moves a store (953, 1083): a round in hand over with
something else behind it, Next moving on, a rule's mark reached, a load laid, a card paid for. Each is the engine's own second, and
what it changes is what the engine's own steps give. A job with no room left stops too, one that runs out of what it
takes slows or stops, and hunger or a fire with nothing to burn comes or goes. A time stands for "at this pace": it stays through a
change of anybody else's, and through tiredness."""
from collections.abc import Iterable
from dataclasses import replace

from ....design.ids import PLAYER
from ....economy.answered import credit, rules_turn, take_off
from ....economy.cardlife.aside import goes_to
from ....economy.cardlife.piles import wanting
from ....economy.cards import paces
from ....economy.hands.called import begins, full_at, marks
from ....economy.hands.claims import going, left_now, of_entry
from ....economy.hands.line_runs import bar_now, barless, left, length, rate_of, running, untapped, whole
from ....economy.hands.mixes import latched, runs, shares_of
from ....economy.hands.days import begun
from ....economy.hands.times import OF, WORKED, round_on
from ....economy.limits.floors import floor, spare
from ....economy.limits.rooms import RULED, has_room, running_now
from ....economy.loads.laying import can_lay, lay_turns, price
from ....economy.loads.lying import by_load, count_of, lies
from ....economy.needs.rules_over import live_taps
from ....economy.plan import NIGHTFALL
from ....economy.settling import notch
from ....economy.settling.instant import Instant
from ....economy.settling.moving import after as settled
from ....economy.settling.spans import moved, reaches
from ....economy.shares import NONE, parted
from ....economy.stages import started_once
from ....economy.state import Day, Economy, QueuedHours
from ....economy.stores import Town, amount_in, cap, open_backings
from ....engine.core.ids import CardId, MixId, StoreId
from .crossed import needs, second, with_amount

Hands = tuple[CardId | None, MixId | QueuedHours | None]
"""The job in hand, and the mix that runs or the answer's hours that have a step under way."""


def turning(at: Instant) -> dict[StoreId, int]:
    """Of each store that such a change moves, the first second of one."""
    out = dict[StoreId, int]()
    for when, stores in (*_hands(at), *_gathered(at), *_run_dry(at), *((when, _moved(at, cards)) for when, cards in (*_stopped(at), *_laid(at)))):
        for store in stores:
            out[store] = min(when, out.get(store, when))
    turn, lit = _light(at)
    for store in lit:
        out[store] = min(turn, out.get(store, turn))
    if (when := min((t for t in needs(at) if t is not None), default=None)) is not None:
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


def _light(at: Instant) -> tuple[int, set[StoreId]]:
    """The next dusk or dawn, and the stores that something starts or stops to draw on or to bring to there: what runs on each side of
    it, as the engine settles the two halves of a day (settling/day.py)."""
    town = at.town
    now, dusk = town.economy.time, town.economy.dusk
    dark = now >= dusk
    other = replace(town, economy=replace(town.economy, dusk=now + 1 if dark else now))
    changed = set(running_now(town, at.workers)) ^ set(running_now(other, at.workers))
    return dusk + NIGHTFALL if dark else dusk, {store for use in changed for store, _ in (*use.takes, *use.makes)}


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
        town = with_amount(town, store, max(0, min(there, at.caps[store])))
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
    if hours := going(town.economy):
        return None, replace(hours, to=None)
    now = runs(town, PLAYER)
    return now.card, now.mix


def _paid(before: Town, after: Town) -> set[StoreId]:
    """What the engine's steps took: a card paid for, a load laid."""
    return {store for store in before.economy.stores if amount_in(after.economy, store) < amount_in(before.economy, store)}


def _freed(town: Town, last: bool) -> Economy:
    """As the round in hand is over. `last`: it was the last that its entry of Next asks for."""
    economy = town.economy
    card = economy.days[PLAYER].tap
    assert card is not None
    if (state := economy.cards.get(card)) and state.tapped and not started_once(town.plan.catalogue.cards[card]):
        economy = replace(economy, cards={**economy.cards, card: replace(state, tapped=False)})
    queue = economy.orders.queue
    if (now := running(economy)) and not last:
        n = now[0]
        economy = replace(economy, orders=replace(economy.orders, queue=(*queue[:n], replace(now[1], done=0, of=0), *queue[n + 1:])))
    elif (n := now[0] if now else None if bar_now(economy) else begun(queue, card)) is not None:
        economy = take_off(economy, n)
    else:
        economy = credit(economy, card)
    return barless(economy, card) if bar_now(economy) else untapped(economy)


def _turn_ends(at: Instant) -> int | None:
    """With nothing tapped: when the step of an answer's hours is over, or the round that a rule has before the next one (1202)."""
    economy = at.town.economy
    if hours := going(economy):
        return next((reaches(hands, economy.time, left_now(economy, economy.claims[n])) for n, hands in at.owed.items() if of_entry(economy.claims[n], hours)), None)
    return full_at(at.town, at.table.each) if rules_turn(economy) else None


def _round(at: Instant) -> tuple[int | None, int | None]:
    """When the round in hand is over, and how long each one after it takes. Only a line has more of them."""
    town, now = at.town, at.town.economy.time
    tap = town.economy.days.get(PLAYER, Day(None)).tap
    if tap is None:
        return _turn_ends(at), None
    bar = running(town.economy)
    entry = bar[1] if bar else bar_now(town.economy)
    if entry is None:
        at_work = paces(town, at.table.hands)
        stage = reaches(at_work[tap][0], now, at_work[tap][1]) if tap in at_work else None   # a bar with no steps
        return notch.ends_at(town, at_work) or stage, None
    pace = rate_of(town, at.table.each, tap)
    whole = length(town, replace(entry, done=0, of=0))
    return reaches(pace, now, left(town, entry)), (reaches(pace, now, whole) or now) - now or None


def _ruled_round(at: Instant, when: int) -> tuple[CardId, int, int, int] | None:
    """The line of a later stretch that a rule has the hands on with no tap, what is done at `when` of the round that it is on then, how long that
    round is, and when it ends. None where a rule has them on no such line."""
    town, now = at.town, at.town.economy.time
    line = next((CardId(name.removeprefix(RULED)) for name in town.economy.tallies if name.startswith(RULED)), None)
    if line is None or (on := round_on(town, at.table.each, town.plan.catalogue.cards[line])) is None:
        return None
    pace, (done, of), bar = rate_of(town, at.table.each, line), on, whole(town, town.plan.catalogue.cards[line])
    more = moved(pace, now, when)
    past = done + more - of
    if past < 0:
        done += more
    else:
        done, of = past % bar, bar
    return line, done, of, reaches(pace, now, more + of - done) or when if done else when


def _in_round(town: Town, line: CardId, done: int, of: int) -> Town:
    tallies = {**town.economy.tallies, RULED + line: 1, WORKED + line: done, WORKED + line + OF: of}
    return replace(town, economy=replace(town.economy, tallies=tallies))


def _hands(at: Instant) -> Iterable[tuple[int, set[StoreId]]]:
    """A change of who has the hands or of what is paid for, and the stores that it moves. One that comes in the middle of a round
    acts at its end (SC75)."""
    town = at.town
    day = town.economy.days.get(PLAYER, Day(None))
    first, period = _round(at)
    tap = day.tap
    loads = {card for _, card in live_taps(town) if by_load(town.plan.catalogue.cards[card])}

    def acts(when: int) -> int:
        if first is None or when <= first:
            return first or when
        return when if period is None else first + -(-(when - first) // period) * period

    def over(of: Town, last: bool = False) -> tuple[Hands, set[StoreId], set[CardId]]:
        freed = replace(of, economy=_freed(of, last)) if tap else of if first is None else _latched(replace(of, economy=settled(replace(at, town=of), first)))
        after = _takes_over(freed)
        return _who(after), _paid(freed, after), {card for card in loads if amount_in(after.economy, count_of(card)) > amount_in(freed.economy, count_of(card))}

    def stirred(*hands: Hands, paid: set[StoreId]) -> set[StoreId]:
        mixes = [card for _, mix in hands if mix and not isinstance(mix, QueuedHours) for card in shares_of(town, mix)]
        return paid | _moved(at, (*(card for card, _ in hands if card), *mixes))

    was = _who(town)
    now = running(town.economy)
    times = now[1].times if now else 1
    if first is not None:
        then, paid, _ = over(town, times == 1)
        if then != was or paid:
            yield first, stirred(was, then, paid=paid)
        elif times > 1 and period and (then := over(_last(_by(at, end := first + (times - 1) * period)), True)[0]) != was:
            yield end, stirred(was, then, paid=set())
    stays, paid_now, laid_now = over(town)
    for store, mark in dict.fromkeys(marks(town)):
        if (when := second(at, store, mark)) is None:
            continue
        there = _latched(with_amount(town, store, mark if at.table.rates[store] > 0 else mark - 1))
        ruled = _ruled_round(at, when) if tap is None and first is None else None
        then, paid, laid = over(_in_round(there, *ruled[:3]) if ruled else there)
        if laid - laid_now:   # a load wants no hands, so it waits for no end of a round
            yield when, _moved(at, laid - laid_now)
        if then != stays or paid - paid_now:
            yield acts(when), stirred(was, then, paid=paid - paid_now)
        elif ruled:   # the hands stay to the end of the round (SC75)
            line, _, of, ends = ruled
            then, paid, _ = over(_in_round(there, line, 0, of))
            if then != stays or paid - paid_now:
                yield ends, stirred(was, then, paid=paid - paid_now)


def _gathered(at: Instant) -> Iterable[tuple[int, set[StoreId]]]:
    """What goes into a build's pile goes elsewhere: the pile has all that its stage wants, or, for an entry of Next, that and what the store
    holds have it (1100)."""
    town, now = at.town, at.town.economy.time
    for (card, store), rate in at.table.piles.items():
        full = reaches(rate, now, at.wants[card, store])
        short = at.wants[card, store] - spare(town, store)
        enough = reaches(rate + at.table.rates.get(store, NONE), now, short)
        if enough is not None and (full is None or enough < full) and goes_to(town, at.wants, store) == card:
            then = replace(town, economy=settled(at, enough))
            full = enough if goes_to(then, wanting(then), store) != card else full
        if full is not None:
            yield full, {store}


def _stopped(at: Instant) -> Iterable[tuple[int, tuple[CardId, ...]]]:
    """A job whose stores are all full stops, whoever does it."""
    town, now = at.town, at.town.economy.time
    for source in dict.fromkeys(line.source for line in at.table.lines):
        card = town.plan.catalogue.cards.get(CardId(source))
        if card is None or card.standing is None or by_load(card):
            continue
        rising = {store: cap(town, store) for store, _ in card.standing.makes if amount_in(town.economy, store) < cap(town, store)}
        times = [second(at, store, top) for store, top in rising.items()]
        if not times or None in times:
            continue
        full = town
        for store, top in rising.items():
            full = with_amount(full, store, top)
        if not has_room(full, card):
            yield max(t for t in times if t is not None and t > now), (card.id,)


def _run_dry(at: Instant) -> Iterable[tuple[int, set[StoreId]]]:
    """A store comes to the least that is kept of it, and what its part of what still comes in doesn't feed slows or stops, whoever does it.
    A full store holds back what comes in, a low one doesn't; what a taker itself brings back isn't counted."""
    town, backed = at.town, {b.store for b in open_backings(at.town)}
    for store, rate in at.table.rates.items():
        if rate >= 0 or store in backed or (when := second(at, store, floor(town, store) + 1)) is None:
            continue
        lines = [line for line in at.table.lines if line.store == store]
        takes = {line.source: line for line in lines if line.gets < 0}
        comes = sum((line.want for line in lines if line.want > 0 and line.source not in takes), NONE)
        left = parted(comes, {source: -line.gets for source, line in takes.items()}, town.economy.orders.splits.get(store, {}))
        fed = {source: left[source] / -line.want for source, line in takes.items()}   # of its full pace
        yield when, {line.store for line in at.table.lines if line.source in fed and abs(line.want) * fed[line.source] < abs(line.gets)}


def _laid(at: Instant) -> Iterable[tuple[int, tuple[CardId, ...]]]:
    """A rule or an entry lays its next load, beside whatever the hands do."""
    town = at.town
    asked = [card for _, card in live_taps(town)]
    cards = [card for name in dict.fromkeys(asked) if by_load(card := town.plan.catalogue.cards[name]) and not lies(town.economy.stores, card)]
    for store, mark in lay_turns(town):
        if (when := second(at, store, mark)) is not None:
            yield when, tuple(card.id for card in cards if store in price(card) and can_lay(with_amount(town, store, mark), card))
