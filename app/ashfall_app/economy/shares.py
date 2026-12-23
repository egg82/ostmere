"""What everything that fills or draws on a store gets while the rates hold still (EN35, EN55, EN57, EN124). One table: the rate
of a store is the sum of its lines, and the screen lists those same lines."""
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from fractions import Fraction
from functools import cached_property

from ..design.ids import ConsumerId, EffectId
from ..engine.core.ids import CardId, StoreId

type Source = EffectId | CardId | ConsumerId
type Amounts = tuple[tuple[StoreId, Fraction], ...]
NONE = Fraction(0)
WHOLE = Fraction(1)
ROUNDS = 64
"""A limit on one store moves the limits on the stores before and after it, so they are gone over until nothing moves. The
sheets' own cards settle in a few rounds."""


@dataclass(frozen=True)
class Use:
    """One thing that fills or draws on stores, in items an hour at its full pace. What takes something and makes something slows
    as a whole. It is the first of `makes` that a full store slows it by; the rest only come with it."""

    source: Source
    takes: Amounts = ()
    makes: Amounts = ()
    hands: Fraction = NONE
    """Hand-hours an hour put into it."""


@dataclass(frozen=True)
class Held:
    """How a store stands, as far as the shares go."""

    full: bool = False
    short: bool = False
    """It lives off what comes in."""
    wanted_by: tuple[CardId, ...] = ()
    """Open builds that still want some, which a full store's spare goes to (EN35)."""
    backing: tuple[Source, StoreId] | None = None
    """What makes up all that a short store can't give, and the store it comes out of (EN124)."""
    parts: Mapping[ConsumerId, int] = field(default_factory=dict[ConsumerId, int])
    """The player's, in basis points. One that isn't named has an equal part of what the named ones leave."""
    first_out: tuple[str, ...] = ()
    """Sources that go without before the others do, in that order, those not named before them all (EN56)."""
    fed_last: tuple[str, ...] = ()
    """Sources that go without before any other, together."""


@dataclass(frozen=True)
class Line:
    source: Source
    store: StoreId
    want: Fraction
    """Items an hour at its full pace, below 0 for out of the store."""
    gets: Fraction
    """What it comes to now."""


@dataclass(frozen=True)
class Table:
    lines: tuple[Line, ...]
    piles: Mapping[tuple[CardId, StoreId], Fraction]
    """What goes into each open build's pile, items an hour. The same amounts are among `lines`, as the build's draw."""
    wasted: Mapping[Source, Fraction]
    """Hands making what won't fit in a full store (EN55)."""

    @cached_property
    def rates(self) -> Mapping[StoreId, Fraction]:
        out: dict[StoreId, Fraction] = {}
        for line in self.lines:
            out[line.store] = out.get(line.store, NONE) + line.gets
        return out


def parted(there: Fraction, wants: Mapping[Source, Fraction], parts: Mapping[ConsumerId, int]) -> dict[Source, Fraction]:
    """`there` in parts, equal ones unless `parts` says. What one doesn't want is parted again between the others."""
    out, open_ = dict.fromkeys(wants, NONE), {s: w for s, w in wants.items() if w > 0}
    weights = _weights(tuple(wants), parts)
    while open_ and there > 0:
        whole = sum((weights[s] for s in open_), NONE)
        share = {s: there * weights[s] / whole if whole else there / len(open_) for s in open_}
        met = [s for s in open_ if open_[s] <= share[s]]
        if not met:
            return out | share
        for s in met:
            out[s] = open_.pop(s)
            there -= out[s]
    return out


def _weights(sources: tuple[Source, ...], parts: Mapping[ConsumerId, int]) -> dict[Source, Fraction]:
    named = {s: Fraction(parts[ConsumerId(s)], 10_000) for s in sources if s in parts}
    rest = len(sources) - len(named)
    left = max(NONE, WHOLE - sum(named.values(), NONE))
    return {s: named[s] if s in named else left / rest if named else WHOLE for s in sources}


def fed(there: Fraction, wants: Mapping[Source, Fraction], held: Held) -> dict[Source, Fraction]:
    """What each gets of `there`: those that go out last first, and equal parts between those of one rank."""
    out: dict[Source, Fraction] = {}
    for rank in range(len(held.first_out), -2, -1):
        these = {s: w for s, w in wants.items() if _rank(s, held) == rank}
        got = parted(there, these, held.parts)
        there -= sum(got.values(), NONE)
        out |= got
    return out


def _rank(source: Source, held: Held) -> int:
    return -1 if source in held.fed_last else held.first_out.index(source) + 1 if source in held.first_out else 0


@dataclass(frozen=True)
class _Town:
    uses: tuple[Use, ...]
    held: Mapping[StoreId, Held]
    limits: Mapping[tuple[Source, StoreId], Fraction]
    """How much of its full pace each store leaves each use."""

    def pace(self, use: Use, but: StoreId | None = None) -> Fraction:
        return min((self.limits.get((use.source, s), WHOLE) for s, _ in (*use.takes, *use.makes[:1]) if s != but), default=WHOLE)

    def comes_in(self, store: StoreId, uses: Iterable[Use]) -> Fraction:
        return sum((n * self.pace(u) for u in uses for s, n in u.makes if s == store), NONE)

    def goes_out(self, store: StoreId) -> Fraction:
        return sum((n * self.pace(u) for u in self.uses for s, n in u.takes if s == store), NONE)

    def ready(self, store: StoreId) -> dict[Source, Fraction]:
        """What each would draw if this store never ran out."""
        return {u.source: n * self.pace(u, store) for u in self.uses for s, n in u.takes if s == store}


def _shorted(town: _Town, store: StoreId, held: Held) -> dict[tuple[Source, StoreId], Fraction]:
    wants = town.ready(store)
    got = fed(town.comes_in(store, town.uses), wants, held)
    whole = {u.source: n for u in town.uses for s, n in u.takes if s == store}
    return {(s, store): _of(got[s], wants[s], whole[s]) for s in wants}


def _of(got: Fraction, want: Fraction, whole: Fraction) -> Fraction:
    """One that has all it can use now isn't held back by this store."""
    return WHOLE if got >= want and want > 0 else got / whole if whole else WHOLE


def _slowed(town: _Town, store: StoreId, held: Held) -> dict[tuple[Source, StoreId], Fraction]:
    """What takes something makes no more than is being used, after what comes in for nothing (EN55)."""
    makers = [u for u in town.uses if u.takes and u.makes and u.makes[0][0] == store]
    free = town.comes_in(store, (u for u in town.uses if u not in makers))
    wants = {u.source: u.makes[0][1] * town.pace(u, store) for u in makers}
    got = parted(max(NONE, town.goes_out(store) - free), wants, {})
    return {(u.source, store): _of(got[u.source], wants[u.source], u.makes[0][1]) for u in makers}


def _settled(uses: tuple[Use, ...], held: Mapping[StoreId, Held]) -> _Town:
    town = _Town(uses, held, {})
    for _ in range(ROUNDS):
        limits: dict[tuple[Source, StoreId], Fraction] = {}
        for store, how in held.items():
            if how.full and not how.wanted_by:
                limits |= _slowed(town, store, how)
            if how.short and how.backing is None:
                limits |= _shorted(town, store, how)
        if limits == town.limits:
            break
        town = _Town(uses, held, limits)
    return town


def table(uses: tuple[Use, ...], held: Mapping[StoreId, Held]) -> Table:
    town = _settled(uses, held)
    lines = [Line(u.source, s, sign * n, sign * n * town.pace(u))
             for u in uses for sign, flows in ((-1, u.takes), (1, u.makes)) for s, n in flows]
    piles: dict[tuple[CardId, StoreId], Fraction] = {}
    wasted: dict[Source, Fraction] = {}
    hands = {u.source: u.hands * town.pace(u) for u in uses if u.hands}
    for store, how in held.items():
        over = sum((line.gets for line in lines if line.store == store), NONE)
        if how.full and over > 0 and how.wanted_by:
            for card in how.wanted_by:
                share = piles[card, store] = over / len(how.wanted_by)
                lines.append(Line(card, store, -share, -share))
        elif how.full and over > 0:
            made = sum((line.gets for line in lines if line.store == store and line.gets > 0), NONE)
            for line in [x for x in lines if x.store == store and x.gets > 0 and x.source in hands]:
                wasted[line.source] = max(wasted.get(line.source, NONE), hands[line.source] * over / made)
            lines = [Line(x.source, store, x.want, x.gets * (1 - over / made)) if x.store == store and x.gets > 0 else x
                     for x in lines]
        elif how.short and over < 0 and how.backing is not None:
            source, reserve = how.backing
            lines += [Line(source, store, -over, -over), Line(source, reserve, over, over)]
    return Table(tuple(lines), piles, wasted)
