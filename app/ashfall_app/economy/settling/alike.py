"""Settling a town that stands as it stood before. Rates, waits and counts are read from amounts only by which side of a mark each is on, so
an economy with every amount on the same side, and all else the same, settles to the same table. What isn't surely so is settled anew."""
import math
from bisect import bisect_right
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field, replace
from functools import cached_property
from itertools import pairwise

from ...design.cards import Again
from ...design.conditions import Facts, Value
from ...design.facts import KeptFacts
from ...design.ids import StateId
from ...design.until_change.same import Same
from ...engine.core.ids import CardId, StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..cardlife.comes_round import coming
from ..cardlife.repeats import lines_of
from ..hands.called import marks
from ..hands.line_runs import needs_of, rest_of
from ..hands.times import THEIRS, WORKED
from ..limits import cellar
from ..limits.floors import floor, gathers_from
from ..limits.levels import practice
from ..limits.pools import MADE
from ..limits.rooms import room_turns
from ..needs.town import LEFT
from ..live import LiveFacts
from ..measures import FULL, WEEK, Seen, turns
from ..plan import POST_FUEL, Plan
from ..skills.tops import reach
from ..state import CardState, Economy, Learned, QueuedTap
from ..stores import MEALS, MEAT, amount_in, cellar_room, open_backings
from .instant import Instant, an_hour, noted
from .notch import ends as notch_end

KEEPS = 12
"""How many a loop holds at once, more than the stops of any round there is."""
BY_AMOUNT = (MEALS, StoreId("heap"), StoreId("near_roots"), POST_FUEL)
"""Stores whose very amount is read: a day's food, the post's nights, and the heaps, which are counted in whole things."""


@dataclass(eq=False)
class Known:
    """How one economy came to rest. It holds while the facts do."""

    stands: object
    counts: Mapping[StateId, Value]
    ways: tuple[tuple[Economy, Instant], ...]
    """Each economy on the way, and the instant worked out from it. The last is noted as it is."""
    told: bool = False
    """A count came out otherwise than the facts had it, so the story has yet to look at the town as it stands."""
    still: bool = False
    """Nothing was due, or could begin, once it had."""

    @property
    def raw(self) -> Economy:
        return self.ways[0][0]

    @cached_property
    def until(self) -> int:
        """The first second after it that something reads by itself."""
        economy = self.raw
        times = [economy.dusk, *(when for hurt in economy.hurts for when in (hurt.bed_until, hurt.work_until)),
                 *(load.lands_at for load in economy.loads), *coming(economy, self.ways[0][1].town.plan.catalogue), *(state.ends for state in economy.cards.values() if state.ends is not None),
                 *(state.trip.back_at for state in economy.cards.values() if state.trip), *(since + WEEK for name, since in economy.tallies.items() if name.startswith(FULL))]
        return min((when for when in times if when > economy.time), default=economy.time)

    @cached_property
    def by_amount(self) -> tuple[StoreId, ...]:
        """With a cellar to share, the two that share it too: their caps move with each other."""
        return (*cellar.BOTH, *BY_AMOUNT) if any(cellar_room(at.town, MEAT) for _, at in self.ways) else BY_AMOUNT

    @cached_property
    def lines(self) -> Mapping[StoreId, tuple[int, ...]]:
        """By store, every amount from which up something is one thing, and below which it is another."""
        out: dict[StoreId, set[int]] = {}
        for _, at in self.ways:
            for store, line in _lines(at):
                out.setdefault(store, set()).add(line)
        return {store: tuple(sorted(lines)) for store, lines in out.items()}

    def settles(self, economy: Economy, stands: object) -> Instant | None:
        """What `economy` comes to rest as, if it stands as this one did."""
        if stands is not self.stands or not self.like(economy):
            return None
        for (was, at), (then, _) in pairwise(self.ways):
            economy = noted(_moved(at, was, economy))
            if not _alike(self, then, economy):
                return None
        was, at = self.ways[-1]
        there = _moved(at, was, economy)
        return there if noted(there) == economy else None

    def like(self, economy: Economy) -> bool:
        return self.raw.time <= economy.time < self.until and _alike(self, self.raw, economy)


def _lines(at: Instant) -> Iterator[tuple[StoreId, int]]:
    town = at.town
    yield from turns(Seen(town, at.table, at.full, at.workers, at.day, at.unread))
    yield from marks(town)
    yield from ((pause.store, pause.resume_at) for pause in town.economy.pauses)
    yield from ((b.reserve, math.ceil(b.floor * QUANTITY_SCALE) + 1) for b in open_backings(town))
    yield from ((store, left + floor(town, store, town.plan.catalogue.cards[card])) for (card, store), left in (*at.wants.items(), *at.lacks.items()))
    for store, top in at.caps.items():
        hour, least = an_hour(at, store), floor(town, store)
        yield from ((store, line) for line in (1, least + 1, least + hour, top - hour, top, top + 1))
        yield from ((store, line) for line in gathers_from(town, store) or ())
    for ident in lines_of(town):
        yield from ((store, needs + floor(town, store)) for store, needs in (needs_of(town, rest_of(town.economy, ident)) or {}).items())
    for card in town.plan.standing:
        yield from room_turns(town, card)


def _moved(at: Instant, was: Economy, economy: Economy) -> Instant:
    wants, lacks = ({(card, store): left + _pile(was, card).get(store, 0) - _pile(economy, card).get(store, 0) for (card, store), left in of.items()}
                    for of in (at.wants, at.lacks))
    return replace(at, town=replace(at.town, economy=economy), wants=wants, lacks=lacks)


def _pile(economy: Economy, card: CardId) -> Mapping[StoreId, int]:
    return economy.cards[card].pile if card in economy.cards else {}


_MOVE = frozenset(("time", "stores", "skills", "cards", "tallies"))
_REST = tuple(name for name in Economy.__dataclass_fields__ if name not in _MOVE)
_CARD_REST = tuple(name for name in CardState.__dataclass_fields__ if name not in ("work", "pile", "stage"))


def _alike(known: Known, was: Economy, now: Economy) -> bool:
    plan = known.ways[0][1].town.plan
    marks = practice(plan.catalogue)
    return (all(getattr(was, name) == getattr(now, name) for name in _REST) and _same_sides(known, was, now)
            and _same_cards(known, was, now) and _same_tallies(was, now)
            and was.skills.keys() == now.skills.keys() and all(
                _same_learned(plan, had, now.skills[skill], [mark for of, mark in marks if of == skill]) for skill, had in was.skills.items()))


def _same_sides(known: Known, was: Economy, now: Economy) -> bool:
    if was.stores.keys() != now.stores.keys():
        return False
    for store, there in was.stores.items():
        a, b = there.start_value, now.stores[store].start_value
        if a != b and (store in known.by_amount or bisect_right(lines := known.lines.get(store, ()), a) != bisect_right(lines, b)):
            return False
    return True


def _same_cards(known: Known, was: Economy, now: Economy) -> bool:
    if was.cards.keys() != now.cards.keys():
        return False
    plan = known.ways[0][1].town.plan
    return all(state is (other := now.cards[card]) or _same_card(plan, card, state, other, was) for card, state in was.cards.items()) and all(
        _same_want(known, was, now, card, store) for _, at in known.ways for card, store in {**at.wants, **at.lacks}) and all(
        there == now.cards[card].pile[store] or all((card, store) in at.wants for _, at in known.ways)
        for card, state in was.cards.items() for store, there in state.pile.items())


def _same_card(plan: Plan, card: CardId, was: CardState, now: CardState, economy: Economy) -> bool:
    if was.trip or (was.work is None) != (now.work is None) or was.pile.keys() != now.pile.keys():
        return False
    if was.work and now.work and bool(was.work.start_value) != bool(now.work.start_value):
        return False
    if _past(economy, card, was) != _past(economy, card, now):
        return False
    if was.stage != now.stage and not _past_count(plan, card, min(was.stage, now.stage), economy):
        return False
    return [getattr(was, name) for name in _CARD_REST] == [getattr(now, name) for name in _CARD_REST]


def _past(economy: Economy, card: CardId, state: CardState) -> bool:
    """The hands are due to leave it: its step is done (settling/notch.py). The days are the same in both economies."""
    return state.work is not None and (end := notch_end(economy, card)) is not None and state.work.start_value >= end


def _past_count(plan: Plan, ident: CardId, stage: int, economy: Economy) -> bool:
    """One more of it changes no answer."""
    card, most = plan.catalogue.cards[ident], plan.numbered.get(ident, 0)
    return (card.stages is None and card.again is Again.TAP and most is not None and stage > max(most, *card.needs, 0)
            and not any(isinstance(entry, QueuedTap) and entry.card == ident for entry in economy.orders.queue))


def _same_want(known: Known, was: Economy, now: Economy, card: CardId, store: StoreId) -> bool:
    """What a pile still wants moves as the pile does, so the store is held against each one's own."""
    for before, at in known.ways:
        for left in (of.get((card, store)) for of in (at.wants, at.lacks)):
            if left is None:
                continue
            whole, least = left + _pile(before, card).get(store, 0), floor(at.town, store, at.town.plan.catalogue.cards[card])
            a, b = (whole - _pile(of, card).get(store, 0) for of in (was, now))
            if a <= 0 or b <= 0 or (amount_in(was, store) >= a + least) != (amount_in(now, store) >= b + least):
                return False
    return True


def _same_learned(plan: Plan, a: Learned, b: Learned, marks: list[int]) -> bool:
    if replace(b, work=a.work, ahead=a.ahead, part=a.part) != a or bool(a.ahead) != bool(b.ahead):
        return False
    x, y = a.work.start_value, b.work.start_value
    return x == y or reach(a, plan.catalogue.effects) == reach(b, plan.catalogue.effects) and all((x >= mark) == (y >= mark) for mark in marks)


def _same_tallies(was: Economy, now: Economy) -> bool:
    """What hands have put in, or they or others have made since, is read by nobody but the screen. When a store became full is read a week on, which is a time to stop at."""
    a, b = was.tallies, now.tallies
    if a.keys() != b.keys():
        return False
    return all(n == b[name] or name.startswith((WORKED, THEIRS, MADE)) or name.startswith(LEFT) and bool(n) == bool(b[name]) or name.startswith(FULL) and now.time - b[name] < WEEK for name, n in a.items())


@dataclass(eq=False)
class Rested:
    """How the first instant of the last few loops came to rest, for the next loop over the same facts. The next request's town is the same but for a few
    seconds. `live` is changed by nobody any more: whoever has more to change takes a copy."""

    at: tuple[tuple[LiveFacts, Known], ...] = ()

    def like(self, economy: Economy) -> tuple[LiveFacts, Known] | None:
        return next((one for one in self.at if one[1].like(economy)), None)

    def keep(self, live: LiveFacts, known: Known) -> tuple[LiveFacts, Known]:
        """Four, for the towns a view only supposes: with nobody at work, or the pot filled."""
        self.at = ((live, known), *self.at)[:4]
        return live, known


@dataclass(frozen=True)
class _Loops:
    """What two loops must have in common for one to begin from the other's rest."""

    stands: object
    plan: Plan
    asks: object
    unread: frozenset[StateId]


def _one_town(a: object, b: object) -> bool:
    return isinstance(a, _Loops) and isinstance(b, _Loops) and a.stands is b.stands and a.plan is b.plan and a.asks == b.asks and a.unread == b.unread


_RESTED = Same[Rested](12, _one_town)
"""A request asks after some four towns (as it was, as it came, as looked in on, as shown), each with and without what the story watches."""


def rested(facts: Facts, plan: Plan, asks: object, unread: frozenset[StateId]) -> Rested:
    """Facts that don't say when they change are nobody's to keep."""
    return _RESTED.of(_Loops(facts.stands, plan, asks, unread), Rested) if isinstance(facts, KeptFacts) else Rested()


@dataclass
class Settled:
    """The last few that a loop has come to rest at."""

    known: list[Known] = field(default_factory=list[Known])
    hit: Known | None = None
    """The one that the last answer came by, new or known."""

    def like(self, economy: Economy, stands: object) -> Instant | None:
        for known in self.known:
            if (at := known.settles(economy, stands)) is not None:
                self.hit = known
                return at
        self.hit = None
        return None

    def keep(self, known: Known) -> None:
        self.hit = known
        self.known = [known, *self.known[:KEEPS - 1]]
