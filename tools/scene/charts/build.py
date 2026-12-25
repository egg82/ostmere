"""Draw the map's sheets and all that comes to stand on them, from the points in content/reset/sheets/maps.jsonl (SC34).

    python tools/scene/charts/build.py OUT      # OUT/drawings/map_<sheet>.png, OUT/pieces/map_<sheet>_<ground id>/<case>.png
    python tools/scene/charts/build.py --rows   # these pieces' rows in tools/scene/pieces/files.jsonl

OUT is laid out for pieces/art_folder.py (its DRAWINGS and one OUT) and is never inside the repo. The same rows give the same
bytes. A sheet is drawn once it is in SHEETS, with one function for each of its ground items.
"""
from __future__ import annotations

import json
import sys
import time
from collections.abc import Callable, Mapping
from pathlib import Path as File
from typing import Any

from PIL import Image

HERE = File(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
from charts import ashwood_road, city, waystation_map, whole_land   # tools/scene, on the path from the line above
from charts.hand import Hand, Path, tooth
from charts.hide import hide, pale
from charts.paper import paper

SIZE = (960, 832)
SHEETS: Mapping[str, Mapping[str, Callable[[Hand, Path], None]]] = {
    "ashwood_road": ashwood_road.ITEMS, "waystation_map": waystation_map.ITEMS, "whole_land": whole_land.ITEMS,
    "city": city.ITEMS}
BARE: Mapping[str, Callable[[tuple[int, int], str], Image.Image]] = {
    "ashwood_road": hide, "waystation_map": waystation_map.five, "whole_land": pale, "city": paper}
"""What each is drawn on."""
FILES = HERE.parent / "pieces/files.jsonl"
type Row = dict[str, Any]


def sheets() -> dict[str, Row]:
    """The sheets drawn here, as maps.jsonl has them."""
    every = map(json.loads, (ROOT / "content/reset/sheets/maps.jsonl").read_text().splitlines())
    return {s["id"]: s for s in every if s["id"] in SHEETS}


def shape_of(item: Row) -> str:
    return next(shape for shape in ("at", "line", "box") if shape in item)


def cases(item: Row) -> list[Path]:
    """The points of each of its cases, in their order. A box is its two corners."""
    shape = shape_of(item)
    held = item[shape]
    each = [case[shape] for case in held] if isinstance(held[0], dict) else [held]
    return [[(c[0], c[1])] if shape == "at" else [(c[0], c[1]), (c[2], c[3])] if shape == "box" else [(x, y) for x, y in c] for c in each]


def piece_of(sheet: str, item: Row) -> str:
    return f"map_{sheet}_{item['id']}"


def rows() -> list[Row]:
    """files.jsonl's rows: which file shows each case. A case with no row is left out by the page."""
    return [{"piece": piece_of(s, item), "state": str(n), "file": str(n), "frames": None, "ms": None}
            for s, sheet in sheets().items() for item in sheet["ground"] for n in range(1, len(cases(item)) + 1)]


def stood(img: Image.Image, shape: str, path: Path) -> Image.Image:
    """Cut so that it lies where it was drawn when the page stands it by its foot, or an `at` by its middle
    (game/show/map/sheets.py, `_foot`)."""
    box = img.getbbox()
    assert box, "nothing was drawn"
    xs, ys = [round(x) for x, _ in path], [round(y) for _, y in path]
    x, foot = (min(xs) + max(xs)) // 2, max(ys)
    half = max(x - box[0], box[2] - x, 1)
    if shape != "at":
        return img.crop((x - half, box[1], x + half, foot))
    tall = max(foot - box[1], box[3] - foot, 1)
    return img.crop((x - half, foot - tall, x + half, foot + tall))


def draw(sheet: str, item: Row, n: int, grain: Image.Image, bare: Image.Image) -> Image.Image:
    path = cases(item)[n - 1]
    h = Hand(grain, f"{sheet}/{item['id']}/{n}")
    SHEETS[sheet][item["id"]](h, path)
    return stood(h.drawn(bare), shape_of(item), path)


def build(out: File) -> int:
    """How many pieces were written."""
    (out / "drawings").mkdir(parents=True, exist_ok=True)
    manifest: dict[str, Row] = {}
    for name, sheet in sheets().items():
        grain, bare = tooth(SIZE, name), BARE[name](SIZE, name)
        bare.save(out / "drawings" / f"map_{name}.png")
        for item in sheet["ground"]:
            piece = piece_of(name, item)
            (out / "pieces" / piece).mkdir(parents=True, exist_ok=True)
            states: dict[str, Row] = {}
            for n in range(1, len(cases(item)) + 1):
                img = draw(name, item, n, grain, bare)
                img.save(out / "pieces" / piece / f"{n}.png")
                states[str(n)] = {"file": f"{piece}/{n}.png", "size": list(img.size)}
            manifest[piece] = {"id": piece, "kind": "map", "states": states}
    (out / "pieces/manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    return len(manifest)


def write_rows() -> int:
    """Puts these rows after the others', which pieces/files.py writes."""
    others = [line for line in FILES.read_text().splitlines() if not json.loads(line)["piece"].startswith("map_")]
    mine = [json.dumps(row) for row in rows()]
    FILES.write_text("\n".join([*others, *mine]) + "\n")
    return len(mine)


def main(args: list[str]) -> int:
    if args == ["--rows"]:
        print(f"event=map_rows_written rows={write_rows()}")
        return 0
    if len(args) != 1:
        print(__doc__, file=sys.stderr)
        return 1
    out, began = File(args[0]).expanduser().resolve(), time.monotonic()
    if out.is_relative_to(ROOT):
        print("the drawings never go inside the repo", file=sys.stderr)
        return 1
    print("event=maps_started")
    print(f"event=maps_built pieces={build(out)} seconds={time.monotonic() - began:.1f}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
