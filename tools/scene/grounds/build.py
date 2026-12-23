"""Lay the grounds that the reset's pictures stand on, one for each recipe in recipes/, as pictures.jsonl sizes them.

    python tools/scene/grounds/build.py [OUT] [--only ID ...]     # OUT defaults to $ASHFALL_ASSETS/art/drawings

Writes OUT/<picture>.png, and OUT/ash.png: the ash in the air, which no ground has in it. Needs Pillow and the packs
(~/src/time-fantasy, or TIME_FANTASY=...). The output is bought art: OUT is never inside the repo.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import tomllib
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SHEETS = ROOT / "content/reset/sheets"
sys.path.insert(0, str(HERE.parent))
from grounds import lay   # tools/scene, on the path from the line above

FEET = 5
"""How far to each side of a place its person's feet reach."""


def rows(sheet: str) -> list[dict[str, Any]]:
    return [json.loads(line) for line in (SHEETS / sheet).read_text().splitlines()]


def sizes() -> dict[str, lay.Size]:
    """Every picture's size: the first "w x h" of its record. The map's is the Map tab's, and has none."""
    out: dict[str, lay.Size] = {}
    for r in rows("pictures.jsonl"):
        if found := re.match(r"(\d+) x (\d+)", r["size"]):
            out[r["picture"]] = (int(found[1]), int(found[2]))
    return out


def recipes(where: Path = HERE / "recipes") -> dict[str, lay.Recipe]:
    out: dict[str, lay.Recipe] = {}
    for f in sorted(where.glob("*.toml")):
        for picture, recipe in tomllib.loads(f.read_text()).items():
            if picture in out:
                raise ValueError(f"{picture} has two recipes")
            out[picture] = recipe
    return out


def places(spot: dict[str, Any]) -> list[tuple[int, int]]:
    """Where each person a spot holds has their feet. One that holds nobody is a thing's, and has none."""
    (x, y), (dx, dy) = spot["at"], spot.get("row") or (0, 0)
    return [(x + dx * i, y + dy * i) for i in range(spot["holds"])]


def badly_stood(picture: str, size: lay.Size, recipe: lay.Recipe, spots: list[dict[str, Any]]) -> list[str]:
    """The places of a picture that are outside it, or on water or wall."""
    shut = lay.kinds(size, recipe)
    out: list[str] = []
    for spot in spots:
        if spot["picture"] != picture or not spot.get("at"):
            continue
        for n, (x, y) in enumerate(places(spot), 1):
            if not (FEET <= x < size[0] - FEET and 0 < y <= size[1]):
                out.append(f"{picture}: {spot['id']} place {n} at {x},{y} is outside {size[0]} x {size[1]}")
            elif any(shut.getpixel((at, y - 1)) for at in (x - FEET, x, x + FEET)):
                out.append(f"{picture}: {spot['id']} place {n} at {x},{y} is on water or wall")
    return out


def main() -> int:
    ask = argparse.ArgumentParser(description="Lay the reset's grounds.")
    assets = os.environ.get("ASHFALL_ASSETS")
    ask.add_argument("out", nargs="?", type=Path, default=Path(assets) / "art/drawings" if assets else None)
    ask.add_argument("--only", nargs="+", default=None)
    args = ask.parse_args()
    if args.out is None:
        ask.error("name a directory or set ASHFALL_ASSETS")
    out = args.out.expanduser().resolve()
    if out.is_relative_to(ROOT):
        ask.error("the output is bought art and never goes inside the repo")
    began, book, size, spots = time.monotonic(), recipes(), sizes(), rows("spots.jsonl")
    out.mkdir(parents=True, exist_ok=True)
    wanted: list[str] = args.only or list(book)
    wrong = [w for p in wanted for w in badly_stood(p, size[p], book[p], spots)]
    for w in wrong:
        print(f"event=badly_stood where={w!r}")
    lay.air().save(out / "ash.png")
    for picture in wanted:
        lay.lay(size[picture], book[picture]).convert("RGB").save(out / f"{picture}.png")
    print(f"event=grounds_built grounds={len(wanted)} badly_stood={len(wrong)} seconds={time.monotonic() - began:.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
