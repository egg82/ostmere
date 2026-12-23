"""Cut each person's face from their own figure, for the lines they say (content/reset/requirements/screen.md, SC10).

    python tools/scene/pieces/faces.py [OUT] [--only ID ...]     # OUT defaults to $ASHFALL_ASSETS/art/faces

Writes OUT/<piece>.png for each piece that the people records draw somebody as, so whoever changes looks has a face for each
look. It has no ground: the page puts the person's own colour behind it. Needs Pillow and the packs (~/src/time-fantasy, or
TIME_FANTASY=...). The output is bought art: OUT is never inside the repo.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections.abc import Collection
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from draw import kit   # tools/scene, on the path from the line above
from pieces import build

SIDE = 36
"""Pixels of a face each way: 18 of the packs', the head and the shoulders, at the scene's scale."""
OVER = 2
"""Clear rows over the head."""
SEEN = ("standing_front", "sitting")
"""The state a face is cut from: the first that the piece has. A baby doesn't stand."""


def wanted(drawn: Collection[str], sheets: Path = build.ROOT / "content/reset/sheets") -> list[str]:
    """Every piece that the people records draw somebody as: the one a record names, or the person's own if it is `drawn`."""
    records = [json.loads(line) for f in sorted(sheets.glob("*/people.jsonl")) for line in f.read_text().splitlines()]
    named = {r["piece"] for r in records if r.get("piece")}
    return sorted(named | ({r["person"] for r in records} & set(drawn)))


def face(figure: Image.Image) -> Image.Image:
    """The top of a finished figure, which has its feet in the middle. One shorter than a face is at the bottom of it."""
    out = Image.new("RGBA", (SIDE, SIDE))
    out.paste(figure, ((SIDE - figure.width) // 2, max(OVER, SIDE - figure.height)))
    return out


def main() -> int:
    ask = argparse.ArgumentParser(description="Make the reset's faces.")
    assets = os.environ.get("ASHFALL_ASSETS")
    ask.add_argument("out", nargs="?", type=Path, default=Path(assets) / "art/faces" if assets else None)
    ask.add_argument("--only", nargs="+", default=None)
    args = ask.parse_args()
    if args.out is None:
        ask.error("name a directory or set ASHFALL_ASSETS")
    out = args.out.expanduser().resolve()
    if out.is_relative_to(build.ROOT):
        ask.error("the output is bought art and never goes inside the repo")
    began, table, book = time.monotonic(), {r["id"]: r for r in build.rows()}, build.recipes()
    faces: list[str] = args.only or wanted(table)
    out.mkdir(parents=True, exist_ok=True)
    done: dict[str, build.States] = {}
    for piece in build.in_order(faces, book):
        done[piece] = build.make(table[piece], book, kit.TF, done)
        if piece in faces:
            seen = next(s for s in SEEN if s in done[piece])
            face(build.shown_as(table[piece], done[piece][seen])).save(out / f"{piece}.png")
    print(f"event=faces_built faces={len(faces)} seconds={time.monotonic() - began:.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
