"""The measured pieces of an end played in pieces (tools/saves_plan.py `piece_costs`), as tools/ci_costs.py reads them from
CI's logs: a key is ("pieces", route, chapter, i, n) beside ("ends", route, chapter)."""
from typing import Any


def fold(found: dict[tuple[Any, ...], int]) -> dict[tuple[Any, ...], int]:
    """tools/ci_costs.py's measured costs with each end played in pieces costed as the sum of its pieces (a key is
    ("pieces", route, chapter, i, n)): the end's line is the last piece's cost, kept as that piece's too. An end whose
    pieces are not all there is dropped, since its line is one piece's cost, not the chapter's."""
    out = dict(found)
    for route, chapter, n in {(k[1], k[2], k[4]) for k in found if k[0] == "pieces"}:
        parts = [found.get(("pieces", route, chapter, i, n)) for i in range(1, n)]
        last = out.pop(("ends", route, chapter), None)
        if last is not None and None not in parts:
            out[("ends", route, chapter)] = sum(p for p in parts if p is not None) + last
            out[("pieces", route, chapter, n, n)] = last
    return out


def pieces_rows(measured: dict[tuple[Any, ...], int]) -> dict[str, dict[str, dict[str, Any]]]:
    """The table's `pieces` rows (read by piece_costs) for the ends `measured` holds every piece of: route -> chapter ->
    {"of": n, "s": costs}."""
    rows: dict[str, dict[str, dict[str, Any]]] = {}
    for route, chapter, n in sorted({(k[1], k[2], k[4]) for k in measured if k[0] == "pieces"}):
        parts = [measured.get(("pieces", route, chapter, i, n)) for i in range(1, n + 1)]
        if None not in parts:
            rows.setdefault(route, {})[chapter] = {"of": n, "s": parts}
    return rows
