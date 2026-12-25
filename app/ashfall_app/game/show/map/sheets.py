"""The sheets of the drawn map that have opened (SC34)."""
from ....design.conditions import Cases
from ....design.evaluate import first
from ....design.ids import PlaceId
from ....design.parts.maps import Ground, MapSheet, Point, Points, Shape
from ...drawn import Layer, Light, MarkView, NameView, Picture, PieceView, SheetView
from ...town.files import Files, files_of
from ..desk import Desk

WIDE, HIGH = 960, 832


def sheets(d: Desk) -> tuple[SheetView, ...]:
    looked, pages = d.real.page.looked.sheets, {PlaceId(s.id) for s in d.words.pages if d.facts.holds(s.when)}
    files = files_of(d.words.files)
    return tuple(_sheet(d, m, m.id not in looked, pages, files) for m in d.catalogue.maps if d.facts.holds(m.when))


def _sheet(d: Desk, m: MapSheet, new: bool, pages: set[PlaceId], files: Files) -> SheetView:
    holds, called = d.facts.holds, d.catalogue.called
    pieces = tuple(_thing(d, m.id, g, files) for g in m.ground if holds(g.when))
    picture = Picture(f"map_{m.id}", _now(d, m.shows), WIDE, HIGH, Light.DAY, pieces, (), None)
    marks = tuple(MarkView(k.place, *_now(d, k.at)) for k in m.marks if k.place in pages and holds(k.when))
    names = tuple(NameView(called[n.text], *_now(d, n.at)) for n in m.names if holds(n.when))
    return SheetView(m.id, called[m.title], new, picture, marks, names)


def _now[T](d: Desk, cases: Cases[T]) -> T:
    found = first(cases, d.facts.holds)
    assert found is not None, "the last case always holds"
    return found


def _thing(d: Desk, sheet: str, g: Ground, files: Files) -> PieceView:
    """Its state is which of its cases holds, from 1, once the art's table has a file for that."""
    at = next(n for n, case in enumerate(g.points) if d.facts.holds(case.when))
    piece, state = f"map_{sheet}_{g.id}", str(at + 1)
    x, y = _foot(g.shape, g.points[at].value)
    return files.piece(PieceView(piece, state if (piece, state) in files.rows else None, x, y, layer=Layer.GROUND))


def _foot(shape: Shape, points: Points) -> Point:
    """The middle of an `at`, and of the bottom edge of what a line or a box covers."""
    if shape is Shape.AT:
        return points[0]
    across = [x for x, _ in points]
    return (min(across) + max(across)) // 2, max(y for _, y in points)
