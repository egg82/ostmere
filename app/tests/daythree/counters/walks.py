"""One walk per save a reading runs on, shared by the reads that run it (shifts.py, landings.py). advance is path
independent, so the save a walk already reached on its way to a later time is the save a fresh advance would give,
and a second read of the same save pays only for the times the first did not reach."""
import bisect

from ashfall_app.engine import Rules, Save, advance

STRIDE_S = 900
"""The grid a walk keeps its saves on, from its start: landings.LOOK_S, and every second point is shifts.GRID_S."""
KEPT = 2
"""Walks kept, newest last: a step's reading runs on the saves before and after it."""


class Walk:
    def __init__(self, start: Save, rules: Rules) -> None:
        self.start, self.rules = start, rules
        self.times, self.saves = [start.time], [start]

    def at(self, t: int) -> Save:
        """The start advanced to `t`, from the latest save kept at or before it; each grid point passed is kept."""
        i = bisect.bisect_right(self.times, t) - 1
        if self.times[i] == t:
            return self.saves[i]
        s = self.saves[i]
        grid = self.start.time + (s.time - self.start.time) // STRIDE_S * STRIDE_S + STRIDE_S
        for g in range(grid, t, STRIDE_S):
            s = self._kept(advance(s, self.rules, g))
        return self._kept(advance(s, self.rules, t))

    def _kept(self, s: Save) -> Save:
        i = bisect.bisect_right(self.times, s.time)
        if i == 0 or self.times[i - 1] != s.time:
            self.times.insert(i, s.time)
            self.saves.insert(i, s)
        return s


_walks: list[Walk] = []


def walk(start: Save, rules: Rules) -> Walk:
    """The walk from `start` under `rules`: the one kept for that very save if there is one, else a new one."""
    found = next((w for w in _walks if w.start is start and w.rules is rules), None)
    if found is None:
        found = Walk(start, rules)
        _walks.append(found)
        del _walks[:-KEPT]
    return found
