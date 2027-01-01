"""One work over the facts, and the answer it last gave."""
from collections.abc import Callable
from typing import Any


class Stands:
    """The facts between two changes. What is worked out from them alone hangs here, and goes with them."""

    __slots__ = ("kept",)

    def __init__(self) -> None:
        self.kept: dict[object, Any] = {}


def both(was: object, now: object) -> bool:
    """For `alike`, of a stamp of two objects."""
    return isinstance(was, tuple) and isinstance(now, tuple) and was[0] is now[0] and was[1] is now[1]


class Same[T]:
    """The work may read nothing but the facts and what never changes: not the economy's stores, trips, time or tallies. `stamp` is the facts'
    `stands`, which is another one after every change."""

    def __init__(self, keeps: int = 1, alike: Callable[[object, object], bool] = lambda was, now: was is now) -> None:
        """The last `keeps` answers, for whoever goes to and fro; a `Stands` keeps its own. `alike` tells a stamp from another where it is more than one object."""
        self._keeps, self._alike = keeps, alike
        self._last: tuple[tuple[object, T], ...] = ()

    def of(self, stamp: object, work: Callable[[], T]) -> T:
        if isinstance(stamp, Stands):
            if self not in stamp.kept:
                stamp.kept[self] = work()
            return stamp.kept[self]
        kept = self._last   # one read and one write of it: requests run side by side
        for i, (was, answer) in enumerate(kept):
            if self._alike(was, stamp):
                if i:
                    self._last = kept[i], *kept[:i], *kept[i + 1:]
                return answer
        answer = work()
        self._last = ((stamp, answer), *kept)[:self._keeps]
        return answer
