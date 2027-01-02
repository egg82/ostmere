"""Check where everybody and everything stands: the spots, what somebody goes with, and a page's name and picture."""
from __future__ import annotations

from collections.abc import Iterator
from itertools import pairwise
from pathlib import Path

from sheet_check import Names
from sheet_model import Record, Sheet, shared

WIDE, HIGH = 960, 832
"""The size of a sheet of the map."""
UNMARKED = {"follows", "work", "none"}
"""Spots that are no place in a picture."""


def problems(sheets: list[Sheet], root: Path) -> list[str]:
    pages, pictures, spots = shared(root, "pages"), {p["picture"] for p in shared(root, "pictures")}, shared(root, "spots")
    names, out, drawn = Names(), list[str](), set[str]()
    places, ids = {p["place"] for p in pages}, {s["id"] for s in spots}
    for sheet in sheets:
        names.add(sheet)
        drawn |= {s["id"] for s in sheet["scene"]}
        out += [f"{sheet.id}: {x}" for x in (*_pages(sheet, places, pictures, names), *_stands(sheet, ids, drawn, names), *_leads(sheet, places, names))]
    for page in pages:
        out += [f"page {page['place']}: {w}" for key, listed in (("name", None), ("picture", pictures)) for w in _cases(page[key], key, listed, names)]
    for page in (p for p in pages if p["place"] != "town"):
        out += [f"page {page['place']}: {w}" for w in _cases(page["reached"], "text", None, names)]
        became: list[Record] = page["became"] or []
        out += [f"page {page['place']}: {w}" for case in became for w in names.wrong(case["when"])]
    words = {w["id"] for w in shared(root, "ui-words")}
    out += [f"map {drawn_map['id']}: {w}" for drawn_map in shared(root, "maps") for w in _map(drawn_map, places, words, names)]
    out += _seats(sheets, shared(root, "pictures"), {s["id"]: s["picture"] for s in spots})
    for drawing in shared(root, "pictures"):
        out += [f"picture {drawing['picture']}: {w}" for w in _seen(drawing, names)]
    for spot in spots:
        out += [f"spot {spot['id']}: {w}" for c in spot.get("instead", []) for w in (*names.wrong(c["when"]), *_listed(c["spot"], "spot", ids - UNMARKED - {spot["id"]}))]
    return out


def _rows(seats: str | list[str] | None) -> list[str] | list[str | None]:
    """The one spot a scene seats people at, or the rows round its table."""
    return seats if isinstance(seats, list) else [seats]


def _told_in(beat: Record) -> list[str | None]:
    """Every picture a scene can be told in, each once."""
    said: str | list[Record] | None = beat.get("backdrop")
    return list(dict.fromkeys(c["picture"] for c in said)) if isinstance(said, list) else [said]


def _seats(sheets: list[Sheet], pictures: list[Record], home: dict[str, str | None]) -> Iterator[str]:
    """Whoever has no spot in a scene's picture has somewhere to stand: a spot of that picture, the scene's own or the picture's."""
    usual = {p["picture"]: p.get("seats") for p in pictures}
    told = [(f"{s.id}: beats {b['id']}", name, b.get("seats", usual.get(name))) for s in sheets for b in s["beats"] for name in _told_in(b) if name in usual.keys() - {"town"}]
    rows = ((who, picture, row) for who, picture, seats in told for row in _rows(seats))
    yield from (f"{who}: no seats called {row} in {picture}" for who, picture, row in rows if home.get(row or "") != picture)


def tap(there: Record | bool, spots: set[str]) -> bool:
    return isinstance(there, dict) and set(there) == {"name", "spot"} and bool(str(there["name"]).strip()) and there["spot"] in spots - UNMARKED


def _pages(sheet: Sheet, places: set[str], pictures: set[str], names: Names) -> Iterator[str]:
    for kind in ("beats", "offers", "play"):
        yield from (f"{kind} {r['id']}: no page called {r.get('place')}" for r in sheet[kind] if r.get("place") not in places)
    yield from (f"beats {b['id']}: {w}" for b in sheet["beats"] for w in _cases(b.get("backdrop"), "picture", pictures, names))


def _all_in(name: str | list[str], known: set[str], many: bool) -> bool:
    """A list only where `many`: the first of its cards on screen."""
    return bool(name) and many and set(name) <= known if isinstance(name, list) else name in known


def _leads(sheet: Sheet, places: set[str], names: Names) -> Iterator[str]:
    """What a goal, a waiting line or a note leads to is there."""
    known = {"place": places, "card": names.by["stage"], "offer": names.by["open"], "tab": {"map"}}
    for r in (*sheet["lines"], *sheet["screen"]):
        to: Record | None = r.get("leads")
        if to is not None and (len(to) != 1 or any(k not in known or not _all_in(v, known[k], k == "card") for k, v in to.items())):
            yield f"{r['id']}: it can't lead to {to}"
    yield from (f"{r['id']}: no page called {r['page']}" for r in sheet["screen"] if "page" in r and r["page"].removeprefix("road:") not in places)


def _stands(sheet: Sheet, spots: set[str], drawn: set[str], names: Names) -> Iterator[str]:
    sides = [(p["person"], p[side]) for p in sheet["people"] for side in ("day", "night") if p[side]]
    for who, side in [*sides, *((s["id"], s) for s in sheet["scene"])]:
        yield from (f"{who}: {w}" for w in _cases(side.get("spot"), "spot", spots, names))
        if "spot" not in side.get("before", {}):
            yield from (f"{who}: {w}" for w in _goes(side, spots, drawn, names))
    yield from (f"scene {s['id']}: drawn neither by day nor by night" for s in sheet["scene"] if not s["day"] and not s["night"])
    yield from (f"card {c['id']}: {w}" for c in sheet["play"] if "spot" in c for w in _cases(c["spot"], "spot", spots - UNMARKED, names))
    yield from (f"line {x['id']}: its tap needs a name and a spot in a picture" for x in sheet["lines"] if "tap" in x and not tap(x["tap"], spots))


def _goes(side: Record, spots: set[str], drawn: set[str], names: Names) -> Iterator[str]:
    """`follows` says what with, and `work` where to be when there is none."""
    spot: str | list[Record] = side["spot"]
    said = {c["spot"] for c in spot} if isinstance(spot, list) else {spot}
    there: Record = side.get("with") or Record()
    known = {"person": names.people, "piece": drawn, "card": names.by["stage"]}
    if ("follows" in said) != ("with" in side):
        yield "`follows` and `with` go together"
    elif "with" in side and (len(there) != 1 or any(k not in known or v not in known[k] for k, v in there.items())):
        yield f"it can't go with {there}"
    if ("work" in said) != ("idle" in side):
        yield "`work` and `idle` go together"
    elif "idle" in side:
        yield from _listed(side["idle"], "spot", spots - UNMARKED)


def _cases(value: str | list[Record] | None, key: str, listed: set[str] | None, names: Names) -> Iterator[str]:
    """One name, or a list of {"when", key} whose last always holds."""
    cases: list[Record] = value if isinstance(value, list) else [{"when": "always", key: value}]
    for case in cases:
        yield from names.wrong(case["when"])
        yield from _listed(case[key], key, listed)
    if not cases or cases[-1]["when"] != "always":
        yield f"no {key} that always holds"


def _map(drawn_map: Record, places: set[str], words: set[str], names: Names) -> Iterator[str]:
    """One sheet of the map: its words, what can be pressed and what is drawn, each somewhere on it."""
    yield from names.wrong(drawn_map["when"])
    yield from _listed(drawn_map["title"], "word", words)
    yield from _cases(drawn_map["shows"], "shows", None, names)
    for mark in drawn_map["marks"]:
        yield from _listed(mark["place"], "page", places)
    for name in drawn_map["names"]:
        yield from _listed(name["text"], "word", words)
    ids = [thing["id"] for thing in drawn_map["ground"]]
    yield from (f"two things called {i}" for i in sorted({i for i in ids if ids.count(i) > 1}))
    if "rim" in drawn_map:
        for key in ("rim_from", "rim_dunes"):
            yield from names.wrong(drawn_map.get(key, "always"))
    lamps = [{"id": "lamps", **drawn_map["lamps"]}] if "lamps" in drawn_map else []
    for thing in (*drawn_map["marks"], *drawn_map["names"], *drawn_map["ground"], *lamps, *drawn_map.get("rim", [])):
        who = thing.get("id") or thing.get("place") or thing["text"]
        yield from (f"{who}: {w}" for w in _lies(thing, names))


def _lies(thing: Record, names: Names) -> Iterator[str]:
    """When it is on the sheet, and that it has one place there, all of it inside the edges."""
    for key in ("when", "until"):
        if key in thing:
            yield from names.wrong(thing[key])
    keys = [k for k in ("at", "line", "box") if k in thing]
    if len(keys) != 1:
        yield "it needs one of at, line and box"
        return
    [key] = keys
    cases: list[Record] = thing[key] if isinstance(thing[key][0], dict) else [{"when": "always", key: thing[key]}]
    yield from _cases(cases, key, None, names)
    for case in cases:
        numbers: list[int] = [n for point in case[key] for n in point] if key == "line" else case[key]
        points = list(zip(numbers[::2], numbers[1::2], strict=True))
        yield from (f"{x}, {y} is off the sheet" for x, y in points if not (0 <= x <= WIDE and 0 <= y <= HIGH))


def _seen(picture: Record, names: Names) -> Iterator[str]:
    """Its views, the largest first, and when there is ash on it."""
    if "ash" in picture:
        yield from names.wrong(picture["ash"])
    if "ash_over" in picture:
        if "ash" not in picture:
            yield "ash over a part of it, and no word on when"
        wide, high = (int(n) for n in picture["size"].split(" x "))
        yield from (f"no part of it is {box}" for box in picture["ash_over"] if not (0 <= box[0] < box[2] <= wide and 0 <= box[1] < box[3] <= high))
    views: list[Record] = picture.get("views") or []
    for view in views:
        yield from names.wrong(view["when"])
    if views and views[-1]["when"] != "always":
        yield "no view that always holds"
    if any(small > large for one, after in pairwise(views) for large, small in zip(one["size"], after["size"], strict=True)):
        yield "a later view is larger than the one before it, so the picture would shrink"


def _listed(value: str | None, key: str, listed: set[str] | None) -> Iterator[str]:
    if not value or listed is not None and value not in listed:
        yield f"no {key} called {value}"
