"""The most that can run on what there is, exactly: what is left to do where levels() finds no answer (balance.py)."""
from collections.abc import Mapping, Sequence
from fractions import Fraction

ZERO = Fraction(0)
type Row = tuple[Mapping[int, Fraction], Fraction]
"""Parts by thing, and what they may come to together, which is never below 0."""


def most(served: Sequence[int], rows: Sequence[Row]) -> tuple[Fraction, ...]:
    """How much of each thing runs, from 0 to 1, with no row over: all alike until a row stops them, those served first (0) before the
    next, and then the most that can still be added. In the answer each thing below 1 is in some row that is used up, or a little more
    of it would have been added."""
    base = _alike(served, rows)
    left = [(row, room - _used(row, base)) for row, room in rows] + [({i: Fraction(1)}, 1 - n) for i, n in enumerate(base)]
    return tuple(n + more for n, more in zip(base, _added(served, left), strict=True))


def _used(row: Mapping[int, Fraction], at: Sequence[Fraction]) -> Fraction:
    return sum((n * at[i] for i, n in row.items()), ZERO)


def _alike(served: Sequence[int], rows: Sequence[Row]) -> list[Fraction]:
    """They rise together, and each row that is used up stops those that use it, so there is a turn for each thing at most."""
    at = [ZERO] * len(served)
    for rank in sorted(set(served)):
        rising: set[int] = {i for i, its in enumerate(served) if its == rank}
        while rising:
            uses: list[tuple[Fraction, Fraction, Mapping[int, Fraction]]] = [
                (sum((n for i, n in row.items() if i in rising), ZERO), room - _used(row, at), row) for row, room in rows]
            by = min([1 - max(at[i] for i in rising), *(room / n for n, room, _ in uses if n > 0)])
            for i in rising:
                at[i] += by
            stopped: set[int] = {i for n, room, row in uses if n > 0 and room == n * by for i, own in row.items() if own > 0}
            rising = {i for i in rising - stopped if at[i] < 1}
    return at


def _added(served: Sequence[int], rows: Sequence[Row]) -> tuple[Fraction, ...]:
    """The most of those served first, then of the next, with no row over.

    It always ends with an answer: nothing at all fits every row, each step goes to a corner that is no worse, and Bland's rule (the
    first that helps goes in, the first that binds goes out) never comes back to one, of which there are only so many."""
    count, ranks = len(served), max(served, default=0) + 1
    table = {count + n: dict(row) for n, (row, _) in enumerate(rows)}
    there = {count + n: room for n, (_, room) in enumerate(rows)}
    gains = {i: tuple(Fraction(rank == r) for r in range(ranks)) for i, rank in enumerate(served)}
    nothing = (ZERO,) * ranks
    while (goes_in := min((i for i, gain in gains.items() if gain > nothing), default=None)) is not None:
        out = min((there[b] / row[goes_in], b) for b, row in table.items() if row.get(goes_in, ZERO) > 0)[1]
        row, n = table.pop(out), there.pop(out)
        by = row.pop(goes_in)
        row, n = {**{i: v / by for i, v in row.items()}, out: 1 / by}, n / by
        for b, other in table.items():
            if m := other.pop(goes_in, ZERO):
                table[b] = {i: v for i in {**other, **row} if (v := other.get(i, ZERO) - m * row.get(i, ZERO))}
                there[b] -= m * n
        gain = gains.pop(goes_in)
        gains = {i: tuple(g - lost * row.get(i, ZERO) for g, lost in zip(gains.get(i, nothing), gain, strict=True)) for i in {**gains, **row}}
        table[goes_in], there[goes_in] = row, n
    return tuple(there.get(i, ZERO) for i in range(count))
