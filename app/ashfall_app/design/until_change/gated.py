"""Records with a `when`, dealt out by the stretch that has to open before each can hold. What waits for a shut one isn't read."""
from collections.abc import Callable
from typing import Protocol

from ..conditions import Atom, Condition, Fact, Join, Name, Op, Value
from .same import Same


class HasWhen(Protocol):
    @property
    def when(self) -> Condition: ...


def gate(when: Condition) -> str | None:
    """A stretch without which the condition can't hold. None: it names none that every way to hold goes through."""
    if isinstance(when, Atom):
        return when.name if when.fact is Fact.OPENED and when.op is Op.TRUE else None
    if isinstance(when, Join) and when.every:
        return next((name for part in when.parts if (name := gate(part))), None)
    return None


class Gated[T: HasWhen]:

    def __init__(self, records: tuple[T, ...]) -> None:
        self._records = tuple((gate(r.when), r) for r in records)
        self._gates = tuple(dict.fromkeys(name for name, _ in self._records if name))
        self._past = dict[frozenset[str], tuple[T, ...]]()
        self.holding = Same[tuple[T, ...]]()
        """Those whose `when` holds."""

    def past(self, value: Callable[[Name], Value | frozenset[str]]) -> tuple[T, ...]:
        """Those whose stretch is open or that have none, in the order they came in."""
        opened = frozenset(name for name in self._gates if value((Fact.OPENED, name)))
        if opened not in self._past:
            self._past[opened] = tuple(r for name, r in self._records if name is None or name in opened)
        return self._past[opened]
