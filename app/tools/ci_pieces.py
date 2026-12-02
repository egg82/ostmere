"""The cost of an end played in pieces (tools/chapter_saves.py `write_piece`), from the chapter-save jobs' logs, for
tools/ci_costs.py: the end's figure is the sum of its pieces, and the pieces' figures go in the table's `pieces` for the
planner (tools/saves_plan.py `piece_costs`). A key is ("pieces", route, chapter, i, n), as ci_costs.parse gives it."""
from typing import Any

Key = tuple[Any, ...]


def fold(found: dict[Key, int]) -> dict[Key, int]:
    """`found` with each end played in pieces costed as the sum of its pieces, its end's line being the last piece's
    cost, which is kept as the last piece's too: an end whose pieces are not all there is dropped, since its line is one
    piece's cost, not the chapter's."""
    out = dict(found)
    for route, chapter, n in {(k[1], k[2], k[4]) for k in found if k[0] == "pieces"}:
        parts = [found.get(("pieces", route, chapter, i, n)) for i in range(1, n)]
        last = out.pop(("ends", route, chapter), None)
        if last is not None and None not in parts:
            out[("ends", route, chapter)] = sum(p for p in parts if p is not None) + last
            out[("pieces", route, chapter, n, n)] = last
    return out


def pieces_rows(measured: dict[Key, int]) -> dict[str, dict[str, dict[str, Any]]]:
    """The table's `pieces` rows for the ends `measured` holds every piece of: route -> chapter -> {"of": n, "s": costs}."""
    rows: dict[str, dict[str, dict[str, Any]]] = {}
    for route, chapter, n in sorted({(k[1], k[2], k[4]) for k in measured if k[0] == "pieces"}):
        parts = [measured.get(("pieces", route, chapter, i, n)) for i in range(1, n + 1)]
        if None not in parts:
            rows.setdefault(route, {})[chapter] = {"of": n, "s": parts}
    return rows
