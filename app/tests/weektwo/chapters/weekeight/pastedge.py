"""A span played on from a save with nobody deciding, cut into equal slices so a check can read each slice in a test of
its own: slice k's end is played on from slice k-1's, which is played first when no test has asked for it, so a slice
read alone covers the same ground and never starts from the save."""
from collections.abc import Callable
from dataclasses import dataclass, field

from ashfall_app.engine import Save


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
