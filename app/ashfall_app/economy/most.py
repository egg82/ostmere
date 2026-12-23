"""The most that can run on what there is, exactly: what is left to do where levels() finds no answer (balance.py)."""
from collections.abc import Mapping, Sequence
from fractions import Fraction

ZERO = Fraction(0)
type Row = tuple[Mapping[int, Fraction], Fraction]
"""Parts by thing, and what they may come to together, which is never below 0."""


def most(served: Sequence[int], rows: Sequence[Row]) -> tuple[Fraction, ...]:
    """How much of each thing runs, from 0 to 1, with no row over: the most of those served first (0), then of the next.

    It always ends with an answer: nothing running fits every row, each step goes to a corner that is no worse, and Bland's rule (the
    first that helps goes in, the first that binds goes out) never comes back to one, of which there are only so many. In the answer
    each thing below 1 is in some row that is used up, or a little more of it would have been better."""
    count, ranks = len(served), max(served, default=0) + 1
    limits: list[Row] = [*rows, *(({i: Fraction(1)}, Fraction(1)) for i in range(count))]
    table = {count + n: dict(row) for n, (row, _) in enumerate(limits)}
    there = {count + n: room for n, (_, room) in enumerate(limits)}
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
