"""What a condition tree holds, given each name's value, and the names it reads."""
from collections.abc import Callable

from .conditions import Atom, Cases, Condition, Name, Not, Op, Value

type Values = Callable[[Name], Value | frozenset[str]]

_ORDER: dict[Op, Callable[[int, int], bool]] = {
    Op.AT_LEAST: int.__ge__, Op.AT_MOST: int.__le__, Op.OVER: int.__gt__, Op.UNDER: int.__lt__}


def holds(when: Condition, value: Values) -> bool:
    if isinstance(when, Atom):
        return _meets(when, value((when.fact, when.name)))
    if isinstance(when, Not):
        return not holds(when.part, value)
    every = when.every
    for part in when.parts:  # a loop, not all() over a generator: every visit reads thousands of these
        if holds(part, value) is not every:
            return not every
    return every


def _meets(atom: Atom, got: Value | frozenset[str]) -> bool:
    if atom.op is Op.TRUE:
        return bool(got)
    if isinstance(got, frozenset):
        return (atom.against in got) == (atom.op is Op.IS)
    if atom.op in (Op.IS, Op.IS_NOT):
        return (str(got) == atom.against) == (atom.op is Op.IS)
    assert isinstance(atom.against, int)
    return got is not None and _ORDER[atom.op](int(got), atom.against)


def first[T](cases: Cases[T], holding: Callable[[Condition], bool]) -> T | None:
    """The value of the first case that holds, or None."""
    return next((case.value for case in cases if holding(case.when)), None)


def reads(when: Condition) -> frozenset[Name]:
    return when.reads
