"""A span played on from a save with nobody deciding, cut into equal slices so a check can read each slice in a test of
its own: slice k's end is played on from slice k-1's, which is played first when no test has asked for it, so a slice
read alone covers the same ground and never starts from the save."""
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import cache

from ashfall_app.engine import Rules, Save, TriggerId
from ashfall_app.rules.schema import load_opening

PAST_EDGE_S = 3 * 24 * 3600
"""How long past the edge chapter's end the edge check plays on with nobody deciding."""
EDGE_SLICES = 3
"""The edge check's span in slices, one test each: the whole span in one test outran pytest's ceiling on CI."""


@cache
def told() -> frozenset[TriggerId]:
    """The content's triggers whose outcome tells a moment (a story line)."""
    o = load_opening()
    return frozenset(TriggerId(t.id) for t in o.triggers if any(o.line_kinds.get(k) == "story" for k in t.outcome.line_keys))


def told_between(before: Save, after: Save, rules: Rules) -> set[str]:
    """The triggers that tell a moment, fired between two saves of one play under `rules`."""
    ids = [t.id for t in rules.triggers]
    return {str(i) for i, a, b in zip(ids, before.fired, after.fired) if b and not a and i in told()}


@dataclass
class PastEdge:
    start: Save
    step: Callable[[Save, int], Save]
    """The save played on to an instant (engine `advance` under the play's rules)."""
    span_s: int
    slices: int
    _ends: dict[int, Save] = field(default_factory=dict[int, Save])

    def end(self, k: int) -> Save:
        """The save at the end of slice k (1..slices); slice 0's end is the start."""
        assert 0 <= k <= self.slices, k
        if k == 0:
            return self.start
        if k not in self._ends:
            self._ends[k] = self.step(self.end(k - 1), self.start.time + k * self.span_s // self.slices)
        return self._ends[k]
