"""One work over the facts, and the answer it last gave."""
from collections.abc import Callable


class Same[T]:
    """The work may read nothing but the facts and what never changes: not the economy's stores, trips, time or tallies. `stamp` is the facts'
    `stands`, which is another one after every change."""

    def __init__(self) -> None:
        self._last: tuple[object, T] | None = None

    def of(self, stamp: object, work: Callable[[], T]) -> T:
        last = self._last
        if last is not None and last[0] is stamp:
            return last[1]
        answer = work()
        self._last = stamp, answer
        return answer
