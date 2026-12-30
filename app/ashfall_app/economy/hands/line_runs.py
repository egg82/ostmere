"""A line of the mix that is run once, by an entry of the queue or by a rule. The line has the hands as a tapped card has them, by
`Day.tap`, and the entry counts what they do, or `Day.bars` for a rule, since a line keeps no count of its own."""
import math
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ...design.cards import Card, Standing
from ...design.conditions import Facts
from ...design.ids import OPENING, PLAYER, PersonId
from ...engine.core.ids import CardId, StoreId
from ...engine.core.units import RATE_SCALE
from ..limits.floors import spare
from ..limits.rooms import CROWDED, has_begun, has_room, room_turns
from ..loads.lying import count_of
from ..needs.cures import idle_need
from ..settling.once import once
from ..settling.spans import moved, reaches
from ..shares import NONE
from ..skills.tops import faster
from ..stages import runs_by_tap, held_word
from ..state import Day, Economy, Queued, QueuedHours, QueuedMix, QueuedRun, QueuedTap, TapRule
from ..stores import Town, amount_in, line_use
from .days import credited, one_off, placed, same_job, stores_on

HOUR = 3600
SHORTEST = 300
"""The least seconds of all the player's hands in a round of a later stretch's line (854)."""
type Each = Mapping[PersonId, Mapping[CardId, Fraction]]


def by_sheet(card: Card, facts: Facts) -> int:
    """The bar that its record has, as `whole`."""
    return int((card.work(facts.holds) or NONE) * HOUR) * RATE_SCALE


def whole(town: Town, card: Card) -> int:
    """Thousandths of a hand-second in its one round, at the pace the card's skill makes of an hour, as every bar is worked. A line of a
    later stretch makes a whole one of its first thing in it, or gives back a whole hour of a need, more if that takes under `SHORTEST`, and if it takes over an hour the
    largest equal part that fits one. Nothing for a line that has none."""
    if card.standing is None or card.stretch == OPENING:
        return by_sheet(card, town.facts)
    use = line_use(town, card, True) if card.standing.makes and runs_by_tap(card) else None
    an_hour = dict(use.makes).get(card.standing.makes[0][0], NONE) if use else _rests(card.standing, town.facts)
    if an_hour <= 0:
        return 0
    makes = Fraction(1, math.ceil(1 / an_hour)) if an_hour < 1 else Fraction(math.ceil(an_hour * SHORTEST / HOUR))
    return math.ceil(makes / an_hour * _pace(town, card) * HOUR * RATE_SCALE)


def _rests(work: Standing, facts: Facts) -> Fraction:
    """The least that an hour of it gives back, so that its round is the same whether or not a fire burns."""
    return min((gives.hours for gives in work.meets.gives if facts.holds(gives.when)), default=NONE) if work.meets else NONE


def length(town: Town, entry: QueuedRun) -> int:
    """The bar of this run. One with work done and no length kept began in the opening, so it is its record's, whatever stretch the card is
    of now."""
    card = town.plan.catalogue.cards[entry.card]
    return entry.of or entry.done and by_sheet(card, town.facts) or whole(town, card)


def left(town: Town, entry: QueuedRun) -> int:
    return max(0, length(town, entry) - entry.done)


def running(economy: Economy) -> tuple[int, QueuedRun] | None:
    """The entry the hands are on, and its place: the first of the line that has them."""
    day = economy.days.get(PLAYER)
    if day and day.tap in day.bars:
        return None
    return next(((n, entry) for n, entry in enumerate(economy.orders.queue) if day and isinstance(entry, QueuedRun) and entry.card == day.tap), None)


def bar_now(economy: Economy) -> QueuedRun | None:
    """The run the hands are on that no entry of the queue counts."""
    day = economy.days.get(PLAYER)
    return QueuedRun(day.tap, day.bars[day.tap]) if day and day.tap is not None and day.tap in day.bars else None


def has_hands(economy: Economy, card: CardId) -> bool:
    return economy.days.get(PLAYER, Day(None)).tap == card


def run_now(economy: Economy) -> QueuedRun | None:
    now = running(economy)
    return now[1] if now else bar_now(economy)


def _begun(town: Town, entry: QueuedRun) -> QueuedRun:
    """With the length that its round has from its beginning to its end. The opening's go by their records."""
    if town.plan.catalogue.cards[entry.card].stretch == OPENING:
        return entry
    return replace(entry, of=length(town, entry if entry.done else replace(entry, of=0)))


def tapped(town: Town, card: CardId, ruled: bool = False) -> Economy:
    """The line has the hands, and goes on from what is done of its bar. The first entry of the queue that runs it counts that, or `Day.bars` if
    a rule asks: its round is none of the entry's times."""
    economy = town.economy
    day = economy.days.get(PLAYER, Day(None))
    n = next((n for n, entry in enumerate(economy.orders.queue) if isinstance(entry, QueuedRun) and entry.card == card), None)
    if n is None or ruled:
        bars = {**day.bars, card: rest_of(economy, card).done}
        queue = tuple(replace(e, done=0, of=0) if at == n and isinstance(e, QueuedRun) else e for at, e in enumerate(economy.orders.queue))
        return replace(economy, days={**economy.days, PLAYER: replace(day, tap=card, bars=bars)}, orders=replace(economy.orders, queue=queue))
    queue = tuple(_begun(town, replace(entry, done=entry.done + day.bars.get(card, 0), rule_first=False)) if at == n and isinstance(entry, QueuedRun) else entry
                  for at, entry in enumerate(economy.orders.queue))
    return replace(barless(economy, card, tap=card), orders=replace(economy.orders, queue=queue))


def barless(economy: Economy, card: CardId, tap: CardId | None = None) -> Economy:
    """Nothing is kept of the line's bar, and `tap` has the hands."""
    day = economy.days.get(PLAYER, Day(None))
    return replace(economy, days={**economy.days, PLAYER: replace(day, tap=tap, bars={c: n for c, n in day.bars.items() if c != card})})


def _pace(town: Town, card: Card) -> Fraction:
    return faster(card, town.facts, town.economy.skills, town.plan.catalogue.effects, town.plan.paced)


def rate_of(town: Town, each: Each, card: CardId) -> Fraction:
    return each.get(PLAYER, {}).get(card, NONE) * _pace(town, town.plan.catalogue.cards[card])


def put_in(town: Town, each: Each, card: CardId, to: int) -> int:
    """What the player's hands do of the line from the economy's own time to `to`. A run does no more than is left of its bar."""
    now, more = run_now(town.economy), moved(rate_of(town, each, card), town.economy.time, to)
    return min(left(town, now), more) if now and now.card == card else more


def counted(town: Town, each: Each, to: int) -> Economy:
    """With what these hands do of the run they are on from the economy's own time to `to`, and nothing else moved."""
    economy, queue = town.economy, town.economy.orders.queue
    if (entry := run_now(economy)) is None:
        return economy
    done = entry.done + put_in(town, each, entry.card, to)
    if (now := running(economy)) is None:
        day = economy.days[PLAYER]
        return replace(economy, days={**economy.days, PLAYER: replace(day, bars={**day.bars, entry.card: done})})
    return replace(economy, orders=replace(economy.orders, queue=(*queue[:now[0]], replace(entry, done=done), *queue[now[0] + 1:])))


def full_at(town: Town, each: Each) -> int | None:
    now = run_now(town.economy)
    return None if now is None else reaches(rate_of(town, each, now.card), town.economy.time, left(town, now))


def needs_of(town: Town, entry: QueuedRun) -> Mapping[StoreId, int] | None:
    """What the rest of it takes, in engine units. None while the line is closed."""
    card = town.plan.catalogue.cards[entry.card]
    use = line_use(town, card, True)
    return None if use is None else {store: math.ceil(n / _pace(town, card) * left(town, entry)) for store, n in use.takes}


def makes_of(town: Town, entry: QueuedRun) -> Mapping[StoreId, int]:
    """What the rest of it makes, in engine units, whether or not there is room. Nothing while the line is closed."""
    card = town.plan.catalogue.cards[entry.card]
    use = line_use(town, card, True)
    return {} if use is None else {store: int(n / _pace(town, card) * left(town, entry)) for store, n in use.makes}


def line_takes(town: Town, card: Card) -> tuple[StoreId, ...]:
    use = line_use(town, card, True)
    return () if use is None else tuple(store for store, _ in use.takes)


def waits_to_fill(town: Town, card: Card) -> bool:
    """A store it takes has run out, and doesn't yet hold an hour's worth again."""
    return bool(town.economy.pauses) and any(pause.store in line_takes(town, card) for pause in town.economy.pauses)


def _open(town: Town, entry: QueuedRun) -> bool:
    """The line can be worked, nothing it takes has run out and waits to fill, and it wouldn't only waste that."""
    needs, card = needs_of(town, entry), town.plan.catalogue.cards[entry.card]
    return needs is not None and not idle_need(town, card) and not any(pause.store in needs for pause in town.economy.pauses) and has_room(town, card)


def rest_of(economy: Economy, card: CardId) -> QueuedRun:
    """The line's bar as `tapped` would take it up."""
    bars = economy.days.get(PLAYER, Day(None)).bars
    entry = next((entry for entry in economy.orders.queue if isinstance(entry, QueuedRun) and entry.card == card), QueuedRun(card))
    return replace(entry, done=entry.done + bars.get(card, 0))


def price_of(town: Town, card: CardId) -> Mapping[StoreId, int]:
    """What the rest of its bar takes, which the stores must hold for it to begin."""
    return needs_of(town, rest_of(town.economy, card)) or {}


def held_line(town: Town, card: CardId) -> bool:
    """A flag holds it and nobody is on it: who is on it finishes the round, a tap's or a rule's, and starts no other. A line for a
    need that nobody has is run by nothing (SC23)."""
    job = town.plan.catalogue.cards[card]
    if job.standing and idle_need(town, job):
        return True
    day = town.economy.days.get(PLAYER, Day(None))
    on_it = has_hands(town.economy, card) or has_begun(town, card) and day.bars.get(card, 0) > 0
    return not on_it and held_word(town.plan.catalogue, town.facts, card) is not None


@once
def can_begin(town: Town, card: CardId) -> bool:
    """The stores hold all that the rest of the bar takes, as they must for a card's price, and one that it makes has room.
    The line that a rule has the hands on has begun."""
    if not _open(town, rest_of(town.economy, card)) or held_line(town, card):
        return False
    return has_begun(town, card) or all(spare(town, store) >= n for store, n in price_of(town, card).items())


def begin_turns(town: Town) -> list[tuple[StoreId, int]]:
    """What each store crosses as an entry can begin, or the line of a rule that is on or goes by no store, as measures.Turn. The line that
    has the hands has begun: what its rest takes falls with the store, so its mark would be crossed each second.
    And what a job that somebody else's rule passed over crosses as there is room again."""
    day = town.economy.days.get(PLAYER, Day(None))
    ruled = [rule.card for n, rule in enumerate(day.rules) if isinstance(rule, TapRule) and stores_on(day, n)]
    lines = [card for card in ruled if town.plan.catalogue.cards[card].standing]
    lines += [entry.card for entry in town.economy.orders.queue if isinstance(entry, QueuedRun)]
    waiting = [card for card in dict.fromkeys(lines) if not has_begun(town, card)]
    crowded = [CardId(name.removeprefix(CROWDED)) for name in town.economy.tallies if name.startswith(CROWDED)]
    return [*((store, n + amount_in(town.economy, store) - spare(town, store)) for card in waiting
              for store, n in price_of(town, card).items()),
            *(turn for card in (*waiting, *crowded) for turn in room_turns(town, town.plan.catalogue.cards[card]))]


def let_go(town: Town) -> Economy:
    """The hands leave a line that has run out of what it takes, has no room for what it makes, or is closed. Its count is kept, but for a round
    that its need has ended."""
    if (economy := _rested(town)) != town.economy:
        return economy
    now = run_now(town.economy)
    return town.economy if now is None or _open(town, now) else untapped(town.economy)


def _rested(town: Town) -> Economy:
    """A round under way of a job whose need is over is done (941): an entry counts it off, and a rule's bar is gone."""
    economy, now, day = town.economy, running(town.economy), town.economy.days.get(PLAYER, Day(None))
    under_way = [(n, e) for n, e in enumerate(economy.orders.queue) if isinstance(e, QueuedRun) and (e.done or now == (n, e))]
    for card in dict.fromkeys((*(e.card for _, e in under_way), *day.bars)):
        work = town.plan.catalogue.cards[card].standing
        if not work or not work.meets or not idle_need(town, town.plan.catalogue.cards[card]):
            continue
        n = next((n for n, e in under_way if e.card == card), None)
        queue = credited(economy.orders.queue, day, card) if n is None else one_off(economy.orders.queue, n)
        return replace(barless(economy, card, tap=None if day.tap == card else day.tap), orders=replace(economy.orders, queue=queue))
    return economy


def untapped(economy: Economy) -> Economy:
    return replace(economy, days={**economy.days, PLAYER: replace(economy.days[PLAYER], tap=None)})


def sent_again(economy: Economy, queue: tuple[Queued, ...]) -> tuple[Queued, ...]:
    """The player's new list. What the game keeps of an entry goes over to the same job's in it, in their order. The one that is under way and
    those that an answer picked stay where they were, with one time at least, whatever the list says of them. The one before the rules stays or goes, and none is put there."""
    now, missing = running(economy), 0
    there = placed(economy.orders.queue)
    fixed, sent = list[tuple[int, Queued]](), [e if there is not None and same_job(e, economy.orders.queue[there]) else _unplaced(e) for e in queue]
    fresh = [True] * len(sent)
    for n, old in enumerate(economy.orders.queue):
        at = next((i for i, new in enumerate(sent) if fresh[i] and same_job(old, new) and _place(old) == _place(new)), None)
        stays = (now is not None and now[0] == n or at is not None and _place(old) or isinstance(old, QueuedHours)
                 or isinstance(old, QueuedTap) and (_held_to(economy, old) or old.answered))
        if at is not None:
            new = sent[at]
            sent[at] = old if isinstance(old, QueuedMix | QueuedHours) or isinstance(new, QueuedMix | QueuedHours) else _times(old, 1 if _place(old) else max(1, new.times))
            fresh[at] = False
        if stays:
            fixed.append((n - missing, (old if isinstance(old, QueuedMix | QueuedHours) else _times(old, 1)) if at is None else sent.pop(at)))
            if at is not None:
                fresh.pop(at)
        elif at is None:
            missing += 1
    sent = [_asked(entry) if new else _unplaced(entry) for entry, new in zip(sent, fresh)]
    for n, entry in fixed:
        sent.insert(n, entry)
    return tuple(sent)


def _held_to(economy: Economy, entry: QueuedTap) -> bool:
    """A step of its own is under way. A load that lies there goes on without its entry, which can be taken out."""
    return entry.began is not None and count_of(entry.card) not in economy.stores


def _times(entry: QueuedTap | QueuedRun, times: int) -> Queued:
    return replace(entry, times=times, taps=min(times, entry.taps))


def _place(entry: Queued) -> bool:
    return isinstance(entry, QueuedTap | QueuedRun) and entry.before_rules


def _asked(entry: Queued) -> Queued:
    """A new one as the game takes it: the job and its times, whatever else an action says of it."""
    return QueuedTap(entry.card, times=entry.times) if isinstance(entry, QueuedTap) else QueuedRun(entry.card, times=entry.times) if isinstance(entry, QueuedRun) else entry


def _unplaced(entry: Queued) -> Queued:
    return replace(entry, before_rules=False, rule_first=False) if isinstance(entry, QueuedTap | QueuedRun) and entry.before_rules else entry
