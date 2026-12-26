"""What each thing can do on what the empty and the full stores leave it, with nobody's hands handed on (EN55, EN57, answers 321 and 359).

An empty store gives equal parts of what comes in to all that draw on it, a full one takes equal parts of what is used from all that
take something to fill it, and a card does only what its part feeds. What one doesn't want of its part goes to the others. What an
empty store's list names (EN56) puts its parts together at the end, and they feed the last to go out first.

Cards feed each other's stores, so the parts are found from the bottom. At first nothing runs that a store could hold back, and each
thing counts as if it wanted all it can do. A part then only ever grows with what others do: more comes in, or more is used. So paces
only rise, and three things happen that are never undone: a store has something to give, a thing has all it wants of a store, and one
that is held by a store with nothing over is held for good and wants only that. There are so many stores and things, so it ends. A
ring of cards that each wait for the one before stands still, as nothing starts it.

One thing is not done, because then more could mean less. Of two cards at the same two empty stores, each held by the other store,
neither's unused part goes to the other: whoever got it would draw more on the store that holds the first. What they leave stays in
the store, up to the hour's worth at which they all start again."""
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from fractions import Fraction

from ...design.ids import ConsumerId
from ...engine.core.ids import StoreId
from ..shares import NONE, WHOLE, Amounts, Held, Source, Use

type Paces = Mapping[Source, Fraction]


@dataclass(frozen=True)
class _Gate:
    """What one store leaves those of one rank."""

    store: StoreId
    full: bool
    weights: Mapping[Source, Fraction]
    """Whom it limits, and how their parts of it compare."""
    before: tuple[Source, ...] = ()
    """Those that are served first."""

    def own(self, use: Use) -> Fraction:
        """What it limits of a use, at its full pace."""
        return of(use.makes[:1] if self.full else use.takes, self.store)


@dataclass(frozen=True)
class _Line:
    """What a pace may come to: `there`, and so much for the pace of each of `by`, which is never below 0."""

    there: Fraction
    by: Mapping[Source, Fraction]

    def at(self, paces: Paces) -> Fraction:
        return self.there + total(n * paces[s] for s, n in self.by.items())


def of(amounts: Amounts, store: StoreId) -> Fraction:
    return total(n for s, n in amounts if s == store)


def total(amounts: Iterable[Fraction]) -> Fraction:
    return sum(amounts, NONE)


def _gates(uses: Mapping[Source, Use], held: Mapping[StoreId, Held], wants: Paces) -> tuple[_Gate, ...]:
    out: list[_Gate] = []
    for store, how in held.items():
        if how.eases and not how.wanted_by:
            if makers := {s: WHOLE for s, u in uses.items() if (u.takes and not u.wastes or s in how.slows) and u.makes and u.makes[0][0] == store}:
                out.append(_Gate(store, True, makers))
        elif how.short and how.backing is None:
            out += _ranks(store, how, [s for s, u in uses.items() if of(u.takes, store)], wants)
    return tuple(out)


def _ranks(store: StoreId, how: Held, drawing: list[Source], wants: Paces) -> list[_Gate]:
    out: list[_Gate] = []
    before: tuple[Source, ...] = ()
    for last in (False, True):
        weights = _weights([s for s in drawing if (s in how.fed_last) is last], how.parts, wants)
        for some in ({s: w for s, w in weights.items() if w}, {s: WHOLE for s, w in weights.items() if not w}):
            if some:
                out.append(_Gate(store, False, some, before))
                before += tuple(some)
    return out


def _in_order(uses: Mapping[Source, Use], held: Mapping[StoreId, Held], wants: Paces, paces: Paces) -> dict[Source, Fraction]:
    """What those on a list have of its empty store, fed from the last to go out to the first, each up to all it wants. Only what draws on
    that store and does nothing else can hand its part on: nothing else hangs on its pace, so the rest of the town stands as it was found."""
    out, named = dict(paces), {str(s): s for s in uses}
    for store, how in held.items():
        listed = [named[name] for name in reversed(how.first_out) if name in named]
        burns = [s for s in listed if how.short and how.backing is None and not uses[s].makes and [taken for taken, _ in uses[s].takes] == [store]]
        there = total(of(uses[s].takes, store) * paces[s] for s in burns)
        for s in burns:
            out[s] = min(wants[s], there / of(uses[s].takes, store))
            there -= out[s] * of(uses[s].takes, store)
    return out


def _weights(sources: list[Source], parts: Mapping[ConsumerId, int], wants: Paces) -> dict[Source, Fraction]:
    """Equal, unless `parts` says. A card that nobody has a share on now doesn't make the others' parts smaller."""
    named = {s: Fraction(parts[ConsumerId(s)], 10_000) for s in sources if s in parts}
    rest = sum(s not in named and wants[s] > 0 for s in sources)
    left = max(NONE, WHOLE - total(named.values())) / max(1, rest)
    return {s: named.get(s, left) if named else WHOLE for s in sources}


class _Parts:
    def __init__(self, uses: Mapping[Source, Use], held: Mapping[StoreId, Held], wants: Paces) -> None:
        self.uses, self.asked, self.wants = uses, wants, dict(wants)
        self.gates = _gates(uses, held, wants)
        self.limits: dict[Source, list[int]] = {s: [] for s in uses}
        for i, gate in enumerate(self.gates):
            for s in gate.weights:
                self.limits[s].append(i)
        self.met = set[tuple[Source, int]]()
        """Who has all they want of a gate."""
        self.gives = set[int]()
        """The gates with something for those that aren't met."""
        self.paces = {s: NONE if self.limits[s] else wants[s] for s in uses}

    def found(self) -> dict[Source, Fraction]:
        while self._more_given() or self._more_held():
            self._rise()
        return self.paces

    def _line(self, gate: _Gate, i: int) -> _Line:
        """What a gate has for those that aren't met, for each unit of their weight."""
        first = {*gate.before, *(s for s in gate.weights if (s, i) in self.met)}
        there, by = NONE, dict[Source, Fraction]()
        for s, use in self.uses.items():
            if gate.full:
                adds, less = of(use.takes, gate.store), gate.own(use) if s in first else NONE if s in gate.weights else of(use.makes, gate.store)
            else:
                adds, less = of(use.makes, gate.store), gate.own(use) if s in first else NONE
            there -= less * self.wants[s]
            if adds:
                by[s] = adds
        parts = total(w for s, w in gate.weights.items() if s not in first)
        return _Line(there / parts, {s: n / parts for s, n in by.items()})

    def _open(self, i: int) -> bool:
        return any((s, i) not in self.met for s in self.gates[i].weights)

    def _limit(self, source: Source, i: int, line: _Line) -> _Line:
        """The pace that a gate leaves one that isn't met there."""
        by = self.gates[i].weights[source] / self.gates[i].own(self.uses[source])
        return _Line(line.there * by, {s: n * by for s, n in line.by.items()})

    def _more_given(self) -> bool:
        lines = {i: self._line(gate, i) for i, gate in enumerate(self.gates) if self._open(i)}
        gives = {i for i, line in lines.items() if line.at(self.paces) > 0 and self._first_met(i)}
        met = {(s, i) for i in lines for s in self.gates[i].weights
               if not self.wants[s] or i in gives and self._limit(s, i, lines[i]).at(self.paces) >= self.wants[s]}
        more = not (gives <= self.gives and met <= self.met)
        self.gives |= gives
        self.met |= met
        return more

    def _first_met(self, i: int) -> bool:
        gate = self.gates[i]
        return all((s, j) in self.met for j, other in enumerate(self.gates) if other.store == gate.store and not other.full
                   for s in other.weights if s in gate.before)

    def _more_held(self) -> bool:
        """Those held by a store with nothing over want no more than they have."""
        held = {s for s, on in self.limits.items() if self.paces[s] < self.wants[s]
                and any((s, i) not in self.met and over(self.gates[i].store, self.uses, self.paces, self.gates[i].full) <= 0 for i in on)}
        self.wants |= {s: self.paces[s] for s in held}
        return bool(held)

    def _rise(self) -> None:
        """To the least paces at which nobody could do more on what the others do now. From all they want each step down solves for the
        limits that bind, and none binds twice in the same way with the others, so this ends."""
        lines = {i: self._line(self.gates[i], i) for i in self.gives if self._open(i)}
        zero = _Line(NONE, {})
        limits = {s: [self._limit(s, i, lines[i]) if i in self.gives else zero for i in on if (s, i) not in self.met]
                  for s, on in self.limits.items() if self.paces[s] < self.wants[s]}
        rising = dict[Source, list[_Line]]()
        while more := {s: ls for s, ls in limits.items() if s not in rising
                       and all(line.at(self.paces) > self.paces[s] or line.by.keys() & rising for line in ls)}:
            rising |= more
        at = self.paces | {s: self.wants[s] for s in rising}
        while True:
            bound = {s: min((_Line(self.wants[s], {}), *ls), key=lambda line: line.at(at)) for s, ls in rising.items()}
            if (nearer := self.paces | _solved(bound, self.paces)) == at:
                break
            at = nearer
        self.paces = at


def _solved(lines: Mapping[Source, _Line], known: Paces) -> dict[Source, Fraction]:
    """The paces that are each what their line makes of the others."""
    rows = {s: (line.there + total(n * known[k] for k, n in line.by.items() if k not in lines), {k: n for k, n in line.by.items() if k in lines})
            for s, line in lines.items()}
    for s in lines:
        there, by = rows[s]
        rest = 1 - by.pop(s, NONE)
        there, by = there / rest, {k: n / rest for k, n in by.items()}
        for other, (its, on) in rows.items():
            if other != s and (n := on.pop(s, NONE)):
                rows[other] = its + n * there, {k: on.get(k, NONE) + n * by.get(k, NONE) for k in {**on, **by}}
        rows[s] = there, by
    return {s: there for s, (there, _) in rows.items()}


def over(store: StoreId, uses: Mapping[Source, Use], paces: Paces, full: bool) -> Fraction:
    """What an empty store has left, or what more of a full one is used than comes in."""
    more = total((of(use.makes, store) - of(use.takes, store)) * paces[s] for s, use in uses.items())
    return -more if full else more


def parts(uses: tuple[Use, ...], held: Mapping[StoreId, Held], wants: Paces,
          kept: Mapping[Source, Fraction] | None = None) -> tuple[dict[Source, Fraction], frozenset[Source]]:
    """The pace of each use, and those that a store holds back, or would if anybody were on them. What takes something to fill a store
    that is over its cap stands still, and leaves its part of every other store to the others. `kept` is what of a pace no store takes
    away, and is counted before the rest (EN56, the player's own work)."""
    known, kept = {use.source: use for use in uses}, kept or {}
    apart = {source: ConsumerId(f"kept:{source}") for source in kept}
    known |= {apart[s]: replace(known[s], source=apart[s]) for s in kept}
    wants = {**wants, **{apart[s]: n for s, n in kept.items()}, **{s: wants[s] - n for s, n in kept.items()}}
    still = {use.source for use in uses if use.makes and (how := held.get(use.makes[0][0]))
             and (use.takes or use.source in how.slows) and how.over and not how.wanted_by}
    still |= {source for how in held.values() for source in how.left_by}
    found = _Parts(known, held, {**wants, **dict.fromkeys(still, NONE)})
    paces = _in_order(known, held, found.asked, found.found())
    back = {s for s, on in found.limits.items() if paces[s] < wants[s]
            or not wants[s] and any(over(found.gates[i].store, known, paces, found.gates[i].full) <= 0 for i in on)}
    for source, own in apart.items():
        paces[source] += paces.pop(own)
    return paces, frozenset(back | still)
