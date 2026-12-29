"""The sheets of the drawn map, each as its row says it and as the catalogue does (test_catalogue_fidelity.py)."""
from collections.abc import Iterable
from typing import Any

import sheet_back as back
from sheet_said import condition, every, full

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.parts.maps import Ground, MapSheet, RimPart, Shape

type Row = dict[str, Any]


def _held(r: Row) -> Any:
    until = (("not", condition(r["until"])),) if "until" in r else ()
    return every(condition(r.get("when", "always")), *until)


def _cases(value: Any, key: str) -> list[Row]:
    listed: list[Row] = value if isinstance(value[0], dict) else [{"when": "always", key: value}]
    return [{"when": condition(c["when"]), key: c[key]} for c in listed]


def _thing(r: Row, name: str) -> Row:
    return {name: r[name], "when": _held(r)} | {key: _cases(r[key], key) for key in ("at", "line", "box") if key in r}


def _drawn(g: Ground) -> Row:
    def plain(points: tuple[tuple[int, int], ...]) -> list[Any]:
        return [*points[0]] if g.shape is Shape.AT else [n for p in points for n in p] if g.shape is Shape.BOX else [[*p] for p in points]
    return {"id": g.id, "when": back.when(g.when), g.shape.value: back.cases(g.points, g.shape.value, plain)}


def _part(p: RimPart) -> Row:
    return _drawn(p) | ({} if p.to is None else {"to": p.to.value})


def _rim(m: MapSheet) -> Row:
    lamps: Row = {} if m.lamps is None else {"lamps": {"when": back.when(m.lamps.when), "line": [[*p] for p in m.lamps.line]}}
    since: Row = {key: back.when(when) for key, when in (("rim_from", m.rim_from), ("rim_dunes", m.rim_dunes)) if when is not None}
    return lamps | since | ({"rim": [_part(x) for x in m.rim]} if m.rim else {})


def _rim_said(r: Row) -> Row:
    lamps = {"lamps": {"when": condition(r["lamps"]["when"]), "line": r["lamps"]["line"]}} if "lamps" in r else {}
    since = {key: condition(r[key]) for key in ("rim_from", "rim_dunes") if key in r}
    rim = {"rim": [_thing(x, "id") | ({"to": x["to"]} if "to" in x else {}) for x in r["rim"]]} if "rim" in r else {}
    return lamps | since | rim


def maps(rows: list[tuple[str, Row]], made: Catalogue) -> Iterable[tuple[str, Row, Row]]:
    for (_, r), m in zip(rows, made.maps, strict=True):
        want = {"id": r["id"], "title": f"heading:{r['title']}", "when": condition(r["when"]), "shows": _cases(r["shows"], "shows"),
                "marks": [_thing(x, "place") for x in r["marks"]],
                "names": [_thing(x | {"text": f"heading:{x['text']}"}, "text") for x in r["names"]],
                "ground": [_thing(x, "id") for x in r["ground"]]} | _rim_said(r)
        got = {"id": m.id, "title": m.title, "when": back.when(m.when), "shows": back.cases(m.shows, "shows"),
               "marks": [{"place": x.place, "when": back.when(x.when), "at": back.cases(x.at, "at", list)} for x in m.marks],
               "names": [{"text": x.text, "when": back.when(x.when), "at": back.cases(x.at, "at", list)} for x in m.names],
               "ground": [_drawn(x) for x in m.ground]} | _rim(m)
        yield m.id, full(want), full(got)
