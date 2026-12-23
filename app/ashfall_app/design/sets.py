"""`sets` (EN10): give a state a value, add to a count, or clear it."""
from collections.abc import Callable, Iterator, Mapping

from .cards import AddTo, Sets, SetTo
from .conditions import Value
from .ids import StateId
from .records import StateDef, StateKind


def read_sets(raw: Mapping[str, Value]) -> Sets:
    """A sheet's `sets`. "+1" adds to a count and null clears."""
    return {StateId(name): AddTo(int(to)) if isinstance(to, str) and to[:1] in "+-" and to[1:].isdigit() else SetTo(to)
            for name, to in raw.items()}


def set_problems(sets: Sets, states: Mapping[StateId, StateDef]) -> Iterator[str]:
    """What `states` doesn't declare: the state, or the value given."""
    for name, to in sets.items():
        state = states.get(name)
        if state is None:
            yield f"sets {name}, which isn't declared"
        elif isinstance(to, AddTo):
            if state.kind is not StateKind.COUNT:
                yield f"adds to {name}, which is no count"
        elif not _fits(state, to.value):
            yield f"sets {name}={to.value}, which isn't declared"


def _fits(state: StateDef, value: Value) -> bool:
    if value is None:
        return state.kind is not StateKind.COUNT
    if state.kind is StateKind.FLAG:
        return isinstance(value, bool)
    if state.kind is StateKind.COUNT:
        return type(value) is int
    return value in state.values


def applied(sets: Sets, value: Callable[[StateId], Value]) -> dict[StateId, Value]:
    """The new value of each state named, from the value it has now. None is cleared."""
    return {name: int(value(name) or 0) + to.by if isinstance(to, AddTo) else to.value for name, to in sets.items()}
