"""The sheets of the drawn map (maps.jsonl)."""
from collections.abc import Callable
from typing import Any

from ..conditions import ALWAYS, Cases, Condition, Not
from ..ids import PlaceId
from ..parts.maps import Ground, Lamps, MapMark, MapName, MapSheet, Point, Points, RimEnd, RimPart, Shape
from .source import Json, Source, both

WIDE, HIGH = 960, 832
CORNERS = 2


def maps_of(src: Source) -> tuple[MapSheet, ...]:
    return tuple(sheet for _, sheet in src.each("maps", lambda _, r: _sheet(src, r)))


def _sheet(src: Source, r: Json) -> MapSheet:
    lamps = _lamps(src, r["lamps"]) if "lamps" in r else None
    rim = tuple(_rim(src, p, lamps) for p in r.get("rim", ()))
    return MapSheet(
        r["id"], _word(src, r["title"]), src.when(r["when"]), _cases(src, r["shows"], "shows", str),
        tuple(MapMark(_page(src, m["place"]), _when(src, m), _cases(src, m["at"], "at", _point)) for m in r["marks"]),
        tuple(MapName(_word(src, n["text"]), _when(src, n), _cases(src, n["at"], "at", _point)) for n in r["names"]),
        tuple(_ground(src, g) for g in r["ground"]),
        lamps, rim,
        src.when(r["rim_from"]) if "rim_from" in r else None,
        src.when(r["rim_dunes"]) if "rim_dunes" in r else None)


def _lamps(src: Source, r: Json) -> Lamps:
    return Lamps(src.when(r["when"]), _points(Shape.LINE, r["line"]))


def _rim(src: Source, r: Json, lamps: Lamps | None) -> RimPart:
    if "box" in r or ("at" in r) == ("line" in r):
        raise ValueError(f"{r['id']} needs one of at and line")
    part = _ground(src, r)
    to = RimEnd(r["to"]) if "to" in r else None
    if to is not None and (lamps is None or any(set(lamps.line) - set(case.value) for case in part.points)):
        raise ValueError(f"{part.id} stops at a lamp, so it runs through every one")
    return RimPart(part.id, part.when, part.shape, part.points, to)


def _ground(src: Source, g: Json) -> Ground:
    said = [shape for shape in Shape if shape.value in g]
    if len(said) != 1:
        raise ValueError(f"{g['id']} needs one of at, line and box")
    shape, = said
    return Ground(g["id"], _when(src, g), shape, _cases(src, g[shape.value], shape.value, lambda value: _points(shape, value)))


def _when(src: Source, r: Json) -> Condition:
    """From its `when`, which may be left out, until its `until`."""
    return both(src.when(r.get("when")), *((Not(src.when(r["until"])),) if "until" in r else ()))


def _cases[T](src: Source, value: Any, key: str, make: Callable[[Any], T]) -> Cases[T]:
    cases = src.cases(value, key, make)
    if cases[-1].when != ALWAYS:
        raise ValueError(f"no {key} that always holds")
    return cases


def _points(shape: Shape, value: Any) -> Points:
    if shape is Shape.AT:
        return (_point(value),)
    points = tuple(_point(p) for p in value) if shape is Shape.LINE else (_point(value[:2]), _point(value[2:]))
    if len(points) < CORNERS:
        raise ValueError(f"a line through {len(points)} points")
    return points


def _point(value: Any) -> Point:
    x, y = value
    if not (0 <= x <= WIDE and 0 <= y <= HIGH):
        raise ValueError(f"{x}, {y} is off the sheet")
    return int(x), int(y)


def _word(src: Source, name: str) -> str:
    kinds = [r["kind"] for _, r in src.rows.get("ui-words", ()) if r["id"] == name]
    if len(kinds) != 1:
        raise ValueError(f"{name} names {len(kinds)} words")
    return f"{kinds[0]}:{name}"


def _page(src: Source, name: str) -> PlaceId:
    if all(name != r["place"] for _, r in src.rows.get("pages", ())):
        raise ValueError(f"no page called {name}")
    return PlaceId(name)
