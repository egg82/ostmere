"""A line of the mix that is run once, by an entry of the queue or by a rule. The line has the hands as a tapped card has them, by
`Day.tap`, and the entry counts what they do, or `Day.bars` for a rule, since a line keeps no count of its own."""
import math
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ...design.cards import Card
from ...design.conditions import Facts
from ...design.ids import OPENING, PLAYER, PersonId
from ...engine.core.ids import CardId, StoreId
from ...engine.core.units import RATE_SCALE
from ..cardlife.run_in import not_short, short_of
from ..limits.floors import spare
from ..limits.rooms import has_begun, has_room, room_turns
from ..settling.spans import moved, reaches
from ..shares import NONE, WHOLE, Worker
from ..skills.tops import faster
from ..stages import runs_by_tap, held_word
from ..state import Day, Economy, Queued, QueuedMix, QueuedRun, QueuedTap, TapRule
from ..stores import Town, amount_in, line_use
from .days import placed, same_job, stores_on

HOUR = 3600
SHORTEST = 300
"""The least seconds of all the player's hands in a round of a later stretch's line (854)."""
type Each = Mapping[PersonId, Mapping[CardId, Fraction]]


def by_sheet(card: Card, facts: Facts) -> int:
    """The bar that its record has, as `whole`."""
    return int((card.work(facts.holds) or NONE) * HOUR) * RATE_SCALE


def whole(town: Town, card: Card) -> int:
    """Thousandths of a hand-second in its one round, at the pace the card's skill makes of an hour, as every bar is worked. A line of a
    later stretch makes a whole one of its first thing in it, more if that takes under `SHORTEST`, and if it takes over an hour the
    largest equal part that fits one. Nothing for a line that has none."""
    if card.standing is None or card.stretch == OPENING:
        return by_sheet(card, town.facts)
    return _bar(town, card, SHORTEST)


def _bar(town: Town, card: Card, shortest: int) -> int:
    """As many whole ones of the line's first thing as take so many seconds, and one at least, or a part of one (`whole`)."""
    use = line_use(town, card, True) if card.standing and runs_by_tap(card) else None
    an_hour = dict(use.makes).get(card.standing.makes[0][0], NONE) if use and card.standing else NONE
    if an_hour <= 0:
        return 0
    makes = Fraction(1, math.ceil(1 / an_hour)) if an_hour < 1 else Fraction(max(1, math.ceil(an_hour * shortest / HOUR)))
    return math.ceil(makes / an_hour * _pace(town, card) * HOUR * RATE_SCALE)


def length(town: Town, entry: QueuedRun) -> int:
    """The bar of this run. One with work done and no length kept began in the opening, so it is its record's, whatever stretch the card is
    of now. A short round of an old save has one whole thing in it."""
    card = town.plan.catalogue.cards[entry.card]
    if entry.of or entry.done and by_sheet(card, town.facts):
        return entry.of or by_sheet(card, town.facts)
    return _bar(town, card, 0) if short_of(town.economy, card) else whole(town, card)


def quicker(town: Town, card: Card) -> Fraction:
    """How many times the player's hands count on the round that a tap has them on, or would have: more than once only on a short round of
    an old save, so that it lasts as long as it was to."""
    run = rest_of(town.economy, card.id)
    if not run.of or (seconds := short_of(town.economy, card)) is None:
        return WHOLE
    return max(WHOLE, run.of / (seconds * RATE_SCALE * _pace(town, card)))


def seconds(town: Town, card: Card, work: int) -> int:
    """So much of a round by hand as the screen says it: hand-seconds, and of a short round of an old save the seconds it takes."""
    times = quicker(town, card)
    return int(work / (WHOLE if times == WHOLE else times * _pace(town, card)) / RATE_SCALE)


def hurried(town: Town, workers: tuple[Worker, ...]) -> tuple[Worker, ...]:
    """With the player's hands counting as `quicker` has them on what a tap has them on, and on nothing else."""
    tap = town.economy.days.get(PLAYER, Day(None)).tap
    if tap is None or (times := quicker(town, town.plan.catalogue.cards[tap])) == WHOLE:
        return workers
    return quickened(workers, tap, times)


def quickened(workers: tuple[Worker, ...], tap: CardId, times: Fraction) -> tuple[Worker, ...]:
    """The player's own hour, apart from those who spend theirs alike, worth so many times more on the one card."""
    out = list[Worker]()
    for worker in workers:
        able, others = dict(worker.people).get(PLAYER), tuple(one for one in worker.people if one[0] != PLAYER)
        if able is None or not any(tap in plan for plan in worker.plans):
            out.append(worker)
            continue
        plans = tuple({card: n if card == tap else n / times for card, n in plan.items()} for plan in worker.plans)
        out.append(replace(worker, people=((PLAYER, able * times),), plans=plans, quick=(tap, times)))
        if others:
            out.append(replace(worker, people=others))
    return tuple(out)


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
    economy, rest = town.economy, rest_of(town.economy, card)
    if not (rest.done or rest.of or has_hands(economy, card)):
        economy = not_short(economy, card)
        town = replace(town, economy=economy)
    day = economy.days.get(PLAYER, Day(None))
    n = next((n for n, entry in enumerate(economy.orders.queue) if isinstance(entry, QueuedRun) and entry.card == card), None)
    if n is None or ruled:
        bars = {**day.bars, card: rest_of(economy, card).done}
        queue = tuple(replace(e, done=0, of=0) if at == n and isinstance(e, QueuedRun) else e for at, e in enumerate(economy.orders.queue))
        return replace(economy, days={**economy.days, PLAYER: replace(day, tap=card, bars=bars)}, orders=replace(economy.orders, queue=queue))
    queue = tuple(_begun(town, replace(entry, done=entry.done + day.bars.get(card, 0))) if at == n and isinstance(entry, QueuedRun) else entry
                  for at, entry in enumerate(economy.orders.queue))
    return replace(barless(economy, card, tap=card), orders=replace(economy.orders, queue=queue))


def barless(economy: Economy, card: CardId, tap: CardId | None = None) -> Economy:
    """Nothing is kept of the line's bar, and `tap` has the hands."""
    day = economy.days.get(PLAYER, Day(None))
    return replace(economy, days={**economy.days, PLAYER: replace(day, tap=tap, bars={c: n for c, n in day.bars.items() if c != card})})


def _pace(town: Town, card: Card) -> Fraction:
    return faster(card, town.facts, town.economy.skills, town.plan.catalogue.effects)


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


def _open(town: Town, entry: QueuedRun) -> bool:
    """The line can be worked, nothing it takes has run out and waits to fill, and it wouldn't only waste that."""
    needs = needs_of(town, entry)
    return needs is not None and not any(pause.store in needs for pause in town.economy.pauses) and has_room(town, town.plan.catalogue.cards[entry.card])


def rest_of(economy: Economy, card: CardId) -> QueuedRun:
    """The line's bar as `tapped` would take it up."""
    bars = economy.days.get(PLAYER, Day(None)).bars
    entry = next((entry for entry in economy.orders.queue if isinstance(entry, QueuedRun) and entry.card == card), QueuedRun(card))
    return replace(entry, done=entry.done + bars.get(card, 0))


def price_of(town: Town, card: CardId) -> Mapping[StoreId, int]:
    """What the rest of its bar takes, which the stores must hold for it to begin."""
    return needs_of(town, rest_of(town.economy, card)) or {}


def held_line(town: Town, card: CardId) -> bool:
    """A flag holds it and nobody is on it: who is on it finishes the round, a tap's or a rule's, and starts no other."""
    day = town.economy.days.get(PLAYER, Day(None))
    on_it = has_hands(town.economy, card) or has_begun(town, card) and day.bars.get(card, 0) > 0
    return not on_it and held_word(town.plan.catalogue, town.facts, card) is not None


def can_begin(town: Town, card: CardId) -> bool:
    """The stores hold all that the rest of the bar takes, as they must for a card's price, and one that it makes has room.
    The line that a rule has the hands on has begun."""
    if not _open(town, rest_of(town.economy, card)) or held_line(town, card):
        return False
    return has_begun(town, card) or all(spare(town, store) >= n for store, n in price_of(town, card).items())


def begin_turns(town: Town) -> list[tuple[StoreId, int]]:
    """What each store crosses as an entry can begin, or the line of a rule that is on or goes by no store, as measures.Turn. The line that
    has the hands has begun: what its rest takes falls with the store, so its mark would be crossed each second."""
    day = town.economy.days.get(PLAYER, Day(None))
    ruled = [rule.card for n, rule in enumerate(day.rules) if isinstance(rule, TapRule) and stores_on(day, n)]
    lines = [card for card in ruled if town.plan.catalogue.cards[card].standing]
    lines += [entry.card for entry in town.economy.orders.queue if isinstance(entry, QueuedRun)]
    waiting = [card for card in dict.fromkeys(lines) if not has_begun(town, card)]
    return [*((store, n + amount_in(town.economy, store) - spare(town, store)) for card in waiting
              for store, n in price_of(town, card).items()),
            *(turn for card in waiting for turn in room_turns(town, town.plan.catalogue.cards[card]))]


def let_go(town: Town) -> Economy:
    """The hands leave a line that has run out of what it takes, has no room for what it makes, or is closed. Its count is kept."""
    now = run_now(town.economy)
    return town.economy if now is None or _open(town, now) else untapped(town.economy)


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
        stays = now is not None and now[0] == n or at is not None and _place(old) or isinstance(old, QueuedTap) and (old.began is not None or old.answered)
        if at is not None:
            new = sent[at]
            sent[at] = old if isinstance(old, QueuedMix) or isinstance(new, QueuedMix) else _times(old, 1 if _place(old) else max(1, new.times))
            fresh[at] = False
        if stays:
            fixed.append((n - missing, (old if isinstance(old, QueuedMix) else _times(old, 1)) if at is None else sent.pop(at)))
            if at is not None:
                fresh.pop(at)
        elif at is None:
            missing += 1
    sent = [_asked(entry) if new else _unplaced(entry) for entry, new in zip(sent, fresh)]
    for n, entry in fixed:
        sent.insert(n, entry)
    return tuple(sent)


def _times(entry: QueuedTap | QueuedRun, times: int) -> Queued:
    return replace(entry, times=times, taps=min(times, entry.taps))


def _place(entry: Queued) -> bool:
    return not isinstance(entry, QueuedMix) and entry.before_rules


def _asked(entry: Queued) -> Queued:
    """A new one as the game takes it: the job and its times, whatever else an action says of it."""
    return QueuedTap(entry.card, times=entry.times) if isinstance(entry, QueuedTap) else QueuedRun(entry.card, times=entry.times) if isinstance(entry, QueuedRun) else entry


def _unplaced(entry: Queued) -> Queued:
    return entry if isinstance(entry, QueuedMix) else replace(entry, before_rules=False, rule_first=False)
