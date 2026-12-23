"""How the hands and the stores settle with each other (EN55, EN57, answer 321). Everything that draws on an empty store gets an equal
part of what comes in, everything that takes something to fill a full one an equal part of what is used, and a card works only as much
as its part feeds. The hands it can't use go to the rest of their mix, which may fill or draw on those same stores. So each limited
store has a level, the most that any one thing gets of it, and each card it limits has one, and all are found together (forms.py).

Freed hands feed back both ways, so the search can fail to end. Then they stay idle, and all that the stores can feed runs, alike
(`_Problem.without`), for as long as the stores stand like that."""
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from fractions import Fraction
from functools import cached_property

from ...design.ids import ConsumerId, PersonId
from ...engine.core.ids import CardId, StoreId
from .forms import NOTHING, Form, Left, Unsettled, fixed, levels, total
from .most import Row, most
from ..shares import NONE, WHOLE, Amounts, Held, Line, Source, Table, Use, Worker

type Hands = tuple[tuple[Mapping[CardId, Form], ...], ...]
"""By worker and then by plan."""


@dataclass(frozen=True)
class _Gate:
    """One store's limit on those of one rank."""

    store: StoreId
    full: bool
    weights: Mapping[Source, Fraction]
    """Whom it limits, and how their parts of it compare."""
    before: tuple[Source, ...] = ()
    """Those that are served first."""


@dataclass(frozen=True)
class _Spread:
    """One plan's hands by card."""

    hands: Mapping[CardId, Form]
    tops: Mapping[CardId, Fraction]
    """Past this a card's own level doesn't hold it back."""
    used: Form


def _spread(there: Form, weights: Mapping[CardId, Fraction], caps: Mapping[CardId, Form], limited: Iterable[CardId]) -> _Spread:
    """In proportion to `weights`, no card more than its cap times its weight."""
    level, held = _filled(there, weights, caps)
    hands = {c: caps[c].by(w) if c in held or level is None else level.by(w) for c, w in weights.items()}
    tops: dict[CardId, Fraction] = {}
    for c in weights.keys() & set(limited):
        free, _ = (level, held) if c not in held else _filled(there, weights, {k: v for k, v in caps.items() if k != c})
        assert free is not None
        tops[c] = free.value
    return _Spread(hands, tops, there if level is not None else total(hands.values()))


def _filled(there: Form, weights: Mapping[CardId, Fraction], caps: Mapping[CardId, Form]) -> tuple[Form | None, frozenset[CardId]]:
    """How far everything not held by its cap is filled, None when all are."""
    held, rest, open_ = set[CardId](), there, sum(weights.values(), NONE)
    for card in sorted(caps.keys() & weights.keys(), key=lambda c: caps[c].value):
        if caps[card].value * open_ > rest.value:
            break
        held.add(card)
        rest, open_ = rest - caps[card].by(weights[card]), open_ - weights[card]
        if len(held) == len(weights):
            return None, frozenset(held)
    return rest.by(1 / open_), frozenset(held)


@dataclass(frozen=True)
class _Problem:
    uses: tuple[Use, ...]
    workers: tuple[Worker, ...]
    held: Mapping[StoreId, Held]
    room: Mapping[CardId, Fraction]
    """The most hands on a card, for one that has so many places."""

    @cached_property
    def whole(self) -> Mapping[CardId, Fraction]:
        """The hands on each card while nothing holds any back."""
        return {c: form.value for c, form in _by_card(self.hands({})[0]).items()}

    @cached_property
    def gates(self) -> tuple[_Gate, ...]:
        out: list[_Gate] = []
        for store, how in self.held.items():
            if how.full and not how.wanted_by:
                if makers := {u.source: WHOLE for u in self.uses if u.takes and u.makes and u.makes[0][0] == store}:
                    out.append(_Gate(store, True, makers))
            elif how.short and how.backing is None:
                out += self._ranks(store, how)
        return tuple(out)

    def _ranks(self, store: StoreId, how: Held) -> list[_Gate]:
        drawing = [u.source for u in self.uses if any(s == store for s, _ in u.takes)]
        out: list[_Gate] = []
        before: tuple[Source, ...] = ()
        for rank in range(len(how.first_out), -2, -1):
            these = [s for s in drawing if _rank(s, how) == rank]
            weights = self._weights(these, how.parts)
            for some in ({s: w for s, w in weights.items() if w}, {s: WHOLE for s, w in weights.items() if not w}):
                if some:
                    out.append(_Gate(store, False, some, before))
                    before += tuple(some)
        return out

    def _weights(self, sources: list[Source], parts: Mapping[ConsumerId, int]) -> dict[Source, Fraction]:
        """Equal, unless `parts` says. A card that nobody has a share on now doesn't make the others' parts smaller."""
        named = {s: Fraction(parts[ConsumerId(s)], 10_000) for s in sources if s in parts}
        rest = sum(s not in named and self.whole.get(CardId(s), WHOLE) > 0 for s in sources)
        left = max(NONE, WHOLE - sum(named.values(), NONE)) / max(1, rest)
        return {s: named.get(s, left) if named else WHOLE for s in sources}

    @cached_property
    def limited(self) -> Mapping[CardId, int]:
        """The cards that a gate or their places limit, each with the place of its own level, after the gates'."""
        cards = {CardId(u.source): None for u in self.uses if u.worked and any(u.source in g.weights for g in self.gates)} | dict.fromkeys(self.room)
        return {card: len(self.gates) + n for n, card in enumerate(cards)}

    @cached_property
    def by_use(self) -> Mapping[Source, tuple[tuple[int, Fraction], ...]]:
        """The gates on each use, and what of its pace one unit of the level allows."""
        out: dict[Source, tuple[tuple[int, Fraction], ...]] = {}
        for use in self.uses:
            makes, takes = dict(use.makes[:1]), dict(use.takes)
            found = [(i, g.weights[use.source] / (makes if g.full else takes)[g.store]) for i, g in enumerate(self.gates)
                     if use.source in g.weights]
            if found:
                out[use.source] = tuple(found)
        return out

    def hands(self, caps: Mapping[CardId, Form], limited: Iterable[CardId] = ()) -> tuple[Hands, Mapping[CardId, Fraction]]:
        out: list[tuple[Mapping[CardId, Form], ...]] = []
        tops: dict[CardId, Fraction] = {}
        for worker in self.workers:
            left, plans = fixed(worker.whole), list[Mapping[CardId, Form]]()
            for plan in worker.plans:
                if left.value <= 0:
                    break
                left = left.by(_sum(plan.values()))
                went = _spread(left, {c: worker.whole * n for c, n in plan.items()}, caps, limited)
                plans.append(went.hands)
                tops |= {c: max(top, tops.get(c, NONE)) for c, top in went.tops.items()}
                left -= went.used
            out.append(tuple(plans))
        return tuple(out), tops

    def limit(self, at: tuple[Form | None, ...], source: Source) -> Form | None:
        """The pace that the gates leave it, None when none of them holds it back."""
        allowed = [level.by(n) for i, n in self.by_use.get(source, ()) if (level := at[i]) is not None]
        allowed += [fixed(self.room[CardId(source)])] if source in self.room else []
        return min(allowed, key=lambda form: form.value, default=None)

    def paces(self, at: tuple[Form | None, ...], hands: Mapping[CardId, Form]) -> dict[Source, Form]:
        out: dict[Source, Form] = {}
        for use in self.uses:
            limit = None if use.worked else self.limit(at, use.source)
            out[use.source] = (hands.get(CardId(use.source), NOTHING) if use.worked else
                               limit if limit is not None and limit.value <= 1 else fixed(WHOLE))
        return out

    def tried(self, at: tuple[Form | None, ...]) -> tuple[Left, ...]:
        caps = {card: cap for card, i in self.limited.items() if (cap := at[i]) is not None}
        by_plan, tops = self.hands(caps, self.limited)
        hands = _by_card(by_plan)
        paces = self.paces(at, hands)
        out = [self._left(gate, paces) for gate in self.gates]
        for card in self.limited:
            limit = self.limit(at, card)
            out.append(Left(None if limit is None else limit - hands.get(card, NOTHING), tops.get(card, NONE)))
        return tuple(out)

    def settled(self) -> tuple[Hands, dict[Source, Fraction]]:
        count = len(self.gates) + len(self.limited)
        at = tuple(None if x is None else fixed(x) for x in levels(count, self.tried)) if count else ()
        by_plan, _ = self.hands({card: cap for card, i in self.limited.items() if (cap := at[i]) is not None})
        return by_plan, {source: form.value for source, form in self.paces(at, _by_card(by_plan)).items()}

    def without(self) -> tuple[Hands, dict[Source, Fraction]]:
        """Every pace with no hands handed on. The equal parts here are of what each wants. Nothing is used that isn't there, and
        whatever is held back is held by a store that comes out even (most.py)."""
        wants: dict[Source, Fraction] = {**self.whole, **{
            u.source: self.whole.get(CardId(u.source), NONE) if u.worked else WHOLE for u in self.uses}}
        bound = {s: i for i, s in enumerate({**{s: None for gate in self.gates for s in gate.weights}, **dict.fromkeys(self.room)})}
        rows = [self._row(gate, bound, wants) for gate in self.gates if not gate.before]
        rows += [({bound[card]: wants.get(card, NONE)}, places) for card, places in self.room.items()]
        parts = most([max((len(g.before) for g in self.gates if s in g.weights), default=0) for s in bound], rows)
        part = dict(zip(bound, parts, strict=True))
        hands = tuple(tuple({c: form.by(part.get(c, WHOLE)) for c, form in plan.items()} for plan in plans) for plans in self.hands({})[0])
        return hands, {u.source: wants[u.source] * part.get(u.source, WHOLE) for u in self.uses}

    def _row(self, gate: _Gate, bound: Mapping[Source, int], wants: Mapping[Source, Fraction]) -> Row:
        """What fills a full store without being slowed by it is lost there, so it takes no room."""
        row, there = dict[int, Fraction](), NONE
        for use in self.uses:
            takes = _of(use.takes, gate.store)
            makes = _of(use.makes[:1] if use.takes else (), gate.store) if gate.full else _of(use.makes, gate.store)
            more = (makes - takes if gate.full else takes - makes) * wants[use.source]
            if use.source in bound:
                row[bound[use.source]] = more
            else:
                there -= more
        return row, there

    def _left(self, gate: _Gate, paces: Mapping[Source, Form]) -> Left:
        own = {u.source: paces[u.source].by(n) for u in self.uses if u.source in gate.weights
               for s, n in (u.makes[:1] if gate.full else u.takes) if s == gate.store}
        makes = total(paces[u.source].by(n) for u in self.uses if not (gate.full and u.source in gate.weights)
                      for s, n in u.makes if s == gate.store)
        takes = total(paces[u.source].by(n) for u in self.uses if gate.full or u.source in gate.before
                      for s, n in u.takes if s == gate.store)
        there = takes - makes if gate.full else makes - takes
        return Left(there - total(own.values()), max((form.value / gate.weights[s] for s, form in own.items()), default=NONE))


def _of(amounts: Amounts, store: StoreId) -> Fraction:
    return _sum(n for s, n in amounts if s == store)


def _rank(source: Source, held: Held) -> int:
    return -1 if source in held.fed_last else held.first_out.index(source) + 1 if source in held.first_out else 0


def _by_card(hands: Hands) -> dict[CardId, Form]:
    out: dict[CardId, list[Form]] = {}
    for plans in hands:
        for plan in plans:
            for card, form in plan.items():
                out.setdefault(card, []).append(form)
    return {card: total(forms) for card, forms in out.items()}


def _each(workers: tuple[Worker, ...], hands: Hands) -> dict[PersonId, Mapping[CardId, Fraction]]:
    out: dict[PersonId, Mapping[CardId, Fraction]] = {}
    for worker, plans in zip(workers, hands, strict=True):
        on = {card: form.value for card, form in _by_card((plans,)).items() if form.value}
        out |= {who: {card: n * able / worker.whole for card, n in on.items()} for who, able in worker.people}
    return out


def table(uses: tuple[Use, ...], workers: tuple[Worker, ...], held: Mapping[StoreId, Held],
          room: Mapping[CardId, Fraction] | None = None) -> Table:
    problem = _Problem(uses, tuple(w for w in workers if w.whole), held, room or {})
    try:
        by_plan, paces = problem.settled()
    except Unsettled:
        by_plan, paces = problem.without()
    hands = _by_card(by_plan)
    wants = {u.source: max(paces[u.source], problem.whole.get(CardId(u.source), NONE)) if u.worked else WHOLE for u in uses}
    lines = [Line(u.source, s, sign * n * wants[u.source], sign * n * paces[u.source])
             for u in uses for sign, flows in ((-1, u.takes), (1, u.makes)) for s, n in flows if wants[u.source]]
    on = {card: form.value for card, form in hands.items() if form.value}
    return _spare(lines, {u.source: paces[u.source] for u in uses if u.worked}, held, on, _each(problem.workers, by_plan))


def _spare(lines: list[Line], working: Mapping[Source, Fraction], held: Mapping[StoreId, Held], hands: Mapping[CardId, Fraction],
           each: Mapping[PersonId, Mapping[CardId, Fraction]]) -> Table:
    """What a full store can't keep goes to the builds that want it, or is lost, and a reserve gives what an empty one can't."""
    piles: dict[tuple[CardId, StoreId], Fraction] = {}
    wasted: dict[Source, Fraction] = {}
    for store, how in held.items():
        over = _sum(line.gets for line in lines if line.store == store)
        if how.full and over > 0 and how.wanted_by:
            for card in how.wanted_by:
                share = piles[card, store] = over / len(how.wanted_by)
                lines.append(Line(card, store, -share, -share))
        elif how.full and over > 0:
            made = _sum(line.gets for line in lines if line.store == store and line.gets > 0)
            for line in [x for x in lines if x.store == store and x.gets > 0 and x.source in working]:
                wasted[line.source] = max(wasted.get(line.source, NONE), working[line.source] * over / made)
            lines = [Line(x.source, store, x.want, x.gets * (1 - over / made)) if x.store == store and x.gets > 0 else x
                     for x in lines]
        elif how.short and over < 0 and how.backing is not None:
            source, reserve = how.backing
            lines += [Line(source, store, -over, -over), Line(source, reserve, over, over)]
    return Table(tuple(lines), piles, wasted, hands, each)


def _sum(amounts: Iterable[Fraction]) -> Fraction:
    return sum(amounts, NONE)
