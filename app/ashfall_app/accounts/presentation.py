"""What a page keeps about the player (api/contract/wire/endpoints.txt, AccountPresentation) only grows: a flag once set stays set and
a list only gains entries. A page's copy can be older than the stored one (a second tab, a second device), so a write
is merged into what is stored: flags OR together, lists are the stored entries then the new ones, a growing number keeps
the higher. What is stored
weighs at most MAX_BODY_BYTES of JSON, as much as one request may carry: past that, nothing more is added."""

import json
from typing import TypeGuard

from .body_limit import MAX_BODY_BYTES
from .interface import Json

NEWEST = {"visits": 200}
"""For a list that keeps its newest entries, how many: past that the oldest go, where any other list stops gaining. The
page's game/book/chronicle.ts MAX_VISITS and the API's MAX_VISITS are the same number."""

_KEYS = {"lesson_ends": "lesson", "visits": "left"}
"""For a list of objects, the field that names an entry: a second entry for one name is the same entry."""

LATEST = {"chapter": "left"}
"""For an object that is replaced, the field that orders two copies: the stored one stays unless the sent one's is
later, and a missing (null) one never replaces it."""

HIGHEST = frozenset({"newest_day_read"})
"""Numbers that only grow: the stored one stays unless the sent one is higher, and a null one never replaces it."""


def _is_list(value: object) -> TypeGuard[list[object]]:
    return isinstance(value, list)


def _is_object(value: object) -> TypeGuard[dict[str, object]]:
    return isinstance(value, dict)


def _name(field: str, item: object) -> object:
    key = _KEYS.get(field)
    if key is not None and _is_object(item):
        return item.get(key)
    return repr(item)


def _weight(value: object) -> int:
    """The bytes `value` adds to the stored JSON, with its separator."""
    return len(json.dumps(value, separators=(",", ":"), ensure_ascii=False).encode()) + 1


def _grown(field: str, stored: list[object], sent: list[object], cap: int, room: int) -> list[object]:
    seen = {_name(field, i) for i in stored}
    grown = list(stored)
    for item in sent:
        if len(grown) >= cap or (cost := _weight(item)) > room:
            break
        if (name := _name(field, item)) not in seen:
            seen.add(name)
            grown.append(item)
            room -= cost
    return grown


def _replaces(stored: object, sent: object, order: str, room: int) -> bool:
    """`sent` takes a LATEST field's place: an object, later than the stored one (or none stored), and within `room`."""
    if not _is_object(sent) or _weight(sent) - (_weight(stored) if stored is not None else 0) > room:
        return False
    if not _is_object(stored):
        return True
    a, b = stored.get(order), sent.get(order)
    return isinstance(a, int) and isinstance(b, int) and b > a


def merge_presentation(stored: Json, sent: Json, cap: int, max_bytes: int = MAX_BODY_BYTES) -> Json:
    """`stored` with `sent` added; a list stops growing at `cap` entries (one in NEWEST keeps its newest instead), and
    nothing is added past `max_bytes` of JSON (the stored ones always stay, but for a NEWEST list's oldest)."""
    merged: Json = dict(stored)
    room = max_bytes - _weight(stored)
    for field, value in sent.items():
        have = merged.get(field)
        if isinstance(value, bool):
            merged[field] = value or have is True
        elif field in HIGHEST:
            if isinstance(value, int) and (not isinstance(have, int) or value > have):
                merged[field] = value
        elif (order := LATEST.get(field)) is not None:
            if _replaces(have, value, order, room):
                room -= _weight(value) - (_weight(have) if have is not None else 0)
                merged[field] = value
        elif _is_list(value):
            kept = have if _is_list(have) else []
            newest = NEWEST.get(field)
            grown = _grown(field, kept, value, len(kept) + len(value) if newest else cap, room)
            room -= sum(_weight(i) for i in grown[len(kept):])
            merged[field] = grown[-newest:] if newest else grown
        else:
            merged[field] = value
    return merged



def visits(p: Json) -> list[tuple[int, int]]:
    """The visits a presentation keeps, as (left, back)."""
    found = p.get("visits")
    out: list[tuple[int, int]] = []
    for v in found if _is_list(found) else []:
        if _is_object(v) and isinstance(left := v.get("left"), int) and isinstance(back := v.get("back"), int):
            out.append((left, back))
    return out


def returned(before: Json, after: Json) -> list[tuple[int, int]]:
    """The visits that `after` keeps and `before` did not: the returns one write brought."""
    had = {left for left, _ in visits(before)}
    return [v for v in visits(after) if v[0] not in had]
