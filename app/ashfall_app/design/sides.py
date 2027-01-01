"""What one side of somebody's record says for itself (format.md, `before`), which pictures are the town, and the reading of a
passed-through record's fields. The compile step's roster and the town picture both come here."""
from collections.abc import Mapping
from typing import TypeGuard

from .conditions import ALWAYS, Case, Cases
from .records import Screen

TOWN = frozenset({"town", "hall", "cellar", "stream", "slope"})
"""The pictures that show the town."""
NOBODY: Case[str | None] = Case(ALWAYS, None)


def _is_map(value: object) -> TypeGuard[Mapping[str, object]]:
    return isinstance(value, Mapping)


def _is_tuple(value: object) -> TypeGuard[tuple[object, ...]]:
    return isinstance(value, tuple)


def _is_list(value: object) -> TypeGuard[list[object]]:
    return isinstance(value, list)


def _is_case(value: object) -> TypeGuard[Case[str]]:
    return isinstance(value, Case)


def parts(value: object) -> Mapping[str, object]:
    """A field with fields of its own. One the sheets leave out or empty has none."""
    return value if _is_map(value) else {}


def listed(value: object) -> tuple[object, ...]:
    return value if _is_tuple(value) else ()


def words(value: object) -> Cases[str]:
    """A word, or the list of them read first match first."""
    if isinstance(value, str):
        return (Case(ALWAYS, value),)
    return tuple(case for case in listed(value) if _is_case(case))


def _is_any_case(value: object) -> TypeGuard[Case[object]]:
    return isinstance(value, Case)


def cases(value: object) -> Cases[object]:
    """A list read first match first, whatever it says."""
    return tuple(case for case in listed(value) if _is_any_case(case))


def point(value: object) -> tuple[int, int]:
    """A pair of pixels; none is no movement."""
    across, down = (int(str(n)) for n in (value if _is_list(value) else listed(value)) or (0, 0))
    return across, down


def seats_of(spot: Mapping[str, object], side: str = "") -> tuple[tuple[int, int], ...]:
    """Where each person a spot `holds` has their feet, from `at` along its `row`. With `rows`, after `of` places the next row
    starts `step` under the first. By day, a spot's `day_seats` are the places."""
    if side == "day" and "day_seats" in spot:
        return tuple(point(p) for p in listed(spot["day_seats"]))
    rows, holds = parts(spot.get("rows")), int(str(spot["holds"]))
    of = int(str(rows.get("of", holds)))
    (x, y), (dx, dy), (sx, sy) = point(spot.get("at")), point(spot.get("row")), point(rows.get("step"))
    return tuple((x + n % of * dx + n // of * sx, y + n % of * dy + n // of * sy) for n in range(holds))


def told(record: Screen, side: str, field: str) -> tuple[str | None, Cases[str | None]]:
    """The `spot` or `pose` of its `day` or `night`: the side to read in the next record down that holds, or else its own."""
    says = parts(record.fields.get(side))
    if not says:
        return None, (NOBODY,)
    below = parts(says.get("before")).get(field)
    if below is not None:
        return str(below), ()
    return None, (*(Case[str | None](case.when, case.value) for case in words(says[field])), NOBODY)
