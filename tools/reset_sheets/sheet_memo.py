"""What has been worked out from a run, each answer kept until something it was read from changes.

A run's fields tell their memo of every change by themselves, so nobody who writes to a run has to remember to.
"""
from __future__ import annotations

import functools
from collections import defaultdict
from collections.abc import Callable, Iterable
from typing import Any, TypeVar

import sheet_conditions as conditions

V = TypeVar("V")
Name = tuple[str, str]
"""Something a condition reads: which part of the run, and the name there."""
Key = Name | str
"""What an answer is kept under: a rule's or a waiting scene's name, or a condition's own text."""
CLOCK: Name = ("clock", "")
PARTS = {"begun": ("stage", "sent", "effort"), "done": ("stage",), "party": ("sent",), "days": ("at",), "visited": ("at",), "sign": ("at",)}
"""The parts of the run a kind of condition reads, where they aren't called the same."""
NEW = object()


@functools.lru_cache(maxsize=None)
def names(when: str) -> tuple[Name, ...]:
    """Everything a condition reads for itself."""
    read = [(part, a.name) for a in conditions.atoms(conditions.parse(when)) for part in PARTS.get(a.kind, (a.kind,))]
    return tuple(dict.fromkeys([*read, *([CLOCK] if any(part == "at" for part, _ in read) else [])]))


class Memo:
    """The answers known now, and who reads what."""

    def __init__(self) -> None:
        self.answers: dict[Key, Any] = {}
        self.readers = defaultdict[Name, list[Key]](list)
        self.filed = set[Key]()

    def keep(self, key: Key, answer: V, reads: Callable[[], Iterable[Name]]) -> V:
        """Keep an answer. `reads` is everything it could have been read from, asked for once."""
        if key not in self.filed:
            self.filed.add(key)
            for name in dict.fromkeys(reads()):
                self.readers[name].append(key)
        self.answers[key] = answer
        return answer

    def changed(self, part: str, name: str) -> None:
        """Drop every answer read from this, and what was read from those."""
        todo: list[Name] = [(part, name)]
        while todo:
            for key in self.readers.get(todo.pop(), ()):
                if self.answers.pop(key, NEW) is not NEW and isinstance(key, tuple):
                    todo.append(key)

    def clear(self) -> None:
        self.answers.clear()
        self.readers.clear()
        self.filed.clear()


def _nobody(_: object) -> None:
    """A copy of a run's field has no memo to tell."""


class Told(dict[str, V]):
    """A dict that tells which names a change touches."""

    def __init__(self, items: Iterable[tuple[str, V]] = (), tell: Callable[[str], None] = _nobody) -> None:
        super().__init__(items)
        self.tell = tell

    def __reduce__(self) -> tuple[Any, ...]:
        return dict, (dict(self),)

    def __setitem__(self, name: str, value: V) -> None:
        old = self.get(name, NEW)
        super().__setitem__(name, value)
        if type(old) is not type(value) or old != value:
            self.tell(name)

    def __delitem__(self, name: str) -> None:
        super().__delitem__(name)
        self.tell(name)


class Listed(list[V]):
    """A list that says at once whether something is in it, and tells what a change touches."""

    def __init__(self, items: Iterable[V] = (), tell: Callable[[V], None] = _nobody) -> None:
        super().__init__(items)
        self.tell, self.names = tell, set(self)

    def __reduce__(self) -> tuple[Any, ...]:
        return list, (list(self),)

    def __contains__(self, name: object) -> bool:
        return name in self.names

    def append(self, name: V) -> None:
        super().append(name)
        self.names.add(name)
        self.tell(name)


def _telling(base: type, how: str) -> Callable[..., Any]:
    """One of the rarer ways to change a dict or a list, which then tells every name that isn't as it was."""
    def change(self: Any, *given: Any) -> Any:
        before = dict(self) if base is dict else dict.fromkeys(self)
        out = getattr(base, how)(self, *given)
        after = self if base is dict else dict.fromkeys(self)
        if base is list:
            self.names = set(after)
        for name in {**before, **after}:
            if before.get(name, NEW) is not after.get(name, NEW):
                self.tell(name)
        return out
    return change


for _how in ("setdefault", "pop", "popitem", "update", "clear", "__ior__"):
    setattr(Told, _how, _telling(dict, _how))
for _how in ("extend", "insert", "remove", "pop", "clear", "__setitem__", "__delitem__", "__iadd__", "__imul__"):
    setattr(Listed, _how, _telling(list, _how))
