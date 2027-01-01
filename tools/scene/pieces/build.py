"""Cut and make the reset's buildings, props, people and effects from the bought packs, as content/reset/sheets/pieces-*.jsonl names them.

    python tools/scene/pieces/build.py [OUT] [--only ID ...]     # OUT defaults to $ASHFALL_ASSETS/art/pieces

Writes OUT/<piece>/<state>.png and OUT/manifest.json: each piece's kind, states with their sizes, and a digest of what it
was made from. Everything is worked at the packs' 1x and written at the scene's 2x; a piece stands on its bottom middle.
Needs Pillow and the packs (~/src/time-fantasy, or TIME_FANTASY=...). The output is bought art: OUT is never inside the repo.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
import tomllib
from collections.abc import Iterable, Mapping
from functools import cache
from pathlib import Path
from typing import Any

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
from draw import kit   # tools/scene, on the path from the line above
from pieces import figures, forms, today
from pieces.forms import drawn
from pieces.ops import trim
from pieces.recipe import MARK, SHAPES, States, flames, states

Row = dict[str, Any]
Recipe = dict[str, str | list[str] | dict[str, str]]
LENS = "kates_lens"
"""A prop that is only ever on somebody's face, so it is made as a person is."""
KINDS = ("building", "prop", "person", "effect")


def todays() -> dict[str, Any]:
    """todays.toml: `figures`, who is drawn as in today's game, `scene`, what its scene code
    draws, and `uses`, who is another piece."""
    return tomllib.loads((HERE / "todays.toml").read_text())


def todays_row(who: str, sheet: str, n: int) -> Row:
    """A piece row as the sheets write one: character `n` of a sheet."""
    return {"id": who, "kind": "person", "from": "owned", "pack": "timefantasy_characters",
            "file": f"timefantasy_characters/sheets/{sheet}.png", "box": [n % 4 * 78, n // 4 * 144, 78, 144]}


def rows(sheets: Path = ROOT / "content/reset/sheets") -> list[Row]:
    lines = [line for f in sorted(sheets.glob("pieces-*.jsonl")) for line in f.read_text().splitlines()]
    kept = [todays_row(who, *at) for who, at in todays()["figures"].items()]
    kept += [{"id": piece, "kind": kind, "from": "today"} for piece, kind in todays()["scene"].items()]
    return [r for r in map(json.loads, lines) if r["kind"] in KINDS] + kept


def recipes(where: Path = HERE / "recipes") -> dict[str, Recipe]:
    """Every theme's recipes in one table; a piece is in one theme only."""
    out: dict[str, Recipe] = {}
    for f in sorted(where.glob("*.toml")):
        for piece, recipe in tomllib.loads(f.read_text()).items():
            if piece in out:
                raise ValueError(f"{piece} has two recipes")
            out[piece] = recipe
    return out


def not_made() -> dict[str, dict[str, str]]:
    """`missing`: pieces the packs can't give, each with its reason. `left`: pieces still to make."""
    return tomllib.loads((HERE / "not_made.toml").read_text())


@cache
def people() -> dict[str, Any]:
    """`wear`: what can be put on anybody. `people`: what each of them is seen doing and wearing."""
    return tomllib.loads((HERE / "people.toml").read_text())


def on_a_person(row: Row) -> bool:
    return row["kind"] == "person" or row["id"] == LENS


def shown_as(row: Row, img: Image.Image) -> Image.Image:
    """At the scene's scale. An effect keeps its whole canvas, so that a loop's frames stay in register."""
    if row.get("from") == "today":
        return img
    if row["kind"] == "effect":
        return kit.up(img)
    if on_a_person(row) and img.size == (figures.SIDE, figures.SIDE):
        return figures.finish(img, lined=row["id"] != "player")
    big = kit.up(trim(img))
    # Several of one person in one picture, beside a cart, keep the line that one alone has.
    return figures.lined_round(big) if row["kind"] == "person" and img.width > figures.SIDE else big


def parts(row: Row) -> list[Row]:
    return row.get("parts") or ([row] if "pack" in row else [])


def cut(part: Row, packs: Path) -> Image.Image:
    img = kit.sheet(packs / part["pack"] / part["file"])
    x, y, w, h = part.get("box") or (0, 0, *img.size)
    if x < 0 or y < 0 or x + w > img.width or y + h > img.height:
        raise ValueError(f"{part['file']}: box {part['box']} is outside {img.size}")
    return img.crop((x, y, x + w, y + h))


def borrowed(recipe: Recipe) -> set[str]:
    """The other pieces a recipe takes states from."""
    layers = [t for v in recipe.values() if not isinstance(v, dict) for t in ([v] if isinstance(v, str) else v)]
    starts = [t.split("|")[0].split() for t in layers]
    return {s[0].rpartition(".")[0] for s in starts if s[0] not in SHAPES and "." in s[0]}


def in_order(wanted: Iterable[str], book: Mapping[str, Recipe]) -> list[str]:
    """The wanted pieces and those they borrow from, each after what it borrows."""
    out: list[str] = []

    def add(piece: str, asked: tuple[str, ...]) -> None:
        if piece in asked:
            raise ValueError(f"recipes go round in a ring: {' '.join((*asked, piece))}")
        for other in sorted(borrowed(book.get(piece, {}))):
            add(other, (*asked, piece))
        if piece not in out:
            out.append(piece)
    for piece in wanted:
        add(piece, ())
    return out


def make(row: Row, book: Mapping[str, Recipe], packs: Path, done: Mapping[str, States]) -> States:
    cuts = [cut(p, packs) for p in parts(row)]
    draw = forms.FORMS.get(row["id"])
    made = states(book.get(row["id"], {}), cuts, done, draw(cuts) if draw else None)
    if "_sheet" not in made or not on_a_person(row):
        return made
    person, wear = people()["people"].get(row["id"], {}), people()["wear"]
    return made | figures.poses(made, person, wear) | figures.marks(made, person, wear)


def flames_name(state: str, looped: Iterable[str]) -> str:
    """What the picture of only what burns in a state is called. A loop's are a loop too."""
    base, _, frame = state.rpartition("_")
    return f"{base}_flames_{frame}" if base in looped else f"{state}_flames"


def burning(recipe: Recipe, made: Iterable[str]) -> dict[str, str]:
    """By a state or a loop of them: the drawing that has only what burns in it, its own or the one its recipe names."""
    names = [n for n in made if not n.startswith("_")]
    looped = loops(names)
    out = {n: str(v["flames"]) for n, v in recipe.items() if isinstance(v, dict) and "flames" in v}
    for n in (n for n in names if f"{MARK}{n}" in set(made)):
        base = n.rpartition("_")[0]
        out |= {base: f"{base}_flames"} if base in looped else {n: f"{n}_flames"}
    return out


def loops(names: Iterable[str]) -> dict[str, dict[str, int]]:
    """The states that are frames of a loop: those of each `<name>_still`."""
    have = set(names)
    return {n.removesuffix("_still"): {"frames": drawn.FRAMES, "ms": drawn.MS} for n in sorted(have) if n.endswith("_still")}


def digest(row: Row, made: States, packs: Path) -> str:
    """Of the row, the files it was cut from and the pixels that came out."""
    h = hashlib.sha256(json.dumps(row, sort_keys=True).encode())
    for f in sorted({f"{p['pack']}/{p['file']}" for p in parts(row)}):
        h.update((packs / f).read_bytes())
    for name in sorted(made):
        h.update(name.encode() + made[name].tobytes())
    return h.hexdigest()


def write(out: Path, table: Mapping[str, Row], order: Iterable[str], book: Mapping[str, Recipe], packs: Path) -> dict[str, Row]:
    done: dict[str, States] = {}
    manifest: dict[str, Row] = {}
    for piece in order:
        done[piece] = make(table[piece], book, packs, done)
        cut_already = {n for n, v in book.get(piece, {}).items() if isinstance(v, dict) and "today" in v}
        """A person's state from today's scene code is at the scene's scale already (pieces/people/at_work.py)."""
        shown = {n: i if n in cut_already else shown_as(table[piece], i) for n, i in done[piece].items() if not n.startswith("_")}
        marks = {n: done[piece][f"{MARK}{n}"] for n in shown if f"{MARK}{n}" in done[piece]}
        marks = {n: i if n in cut_already else shown_as(table[piece], i) for n, i in marks.items()}
        stands = {}
        if table[piece].get("from") == "today":
            stands = {"foot": today.foot(shown)}
            marks = {n: i.crop(today.box(shown)) for n, i in marks.items()}
            shown = {n: i.crop(today.box(shown)) for n, i in shown.items()}
        looped = loops(shown)
        shown |= {flames_name(n, looped): flames(shown[n], marks[n]) for n in marks}
        folder = out / piece
        folder.mkdir(parents=True, exist_ok=True)
        for old in set(folder.glob("*.png")) - {folder / f"{n}.png" for n in shown}:
            old.unlink()
        for name, img in shown.items():
            img.save(folder / f"{name}.png")
        manifest[piece] = {"id": piece, "kind": table[piece]["kind"], "digest": digest(table[piece], done[piece], packs),
                           "loops": loops(shown), "flames": burning(book.get(piece, {}), done[piece]), **stands,
                           "states": {n: {"file": f"{piece}/{n}.png", "size": list(i.size)} for n, i in shown.items()}}
    return manifest


def main() -> int:
    ask = argparse.ArgumentParser(description="Make the reset's pieces.")
    assets = os.environ.get("ASHFALL_ASSETS")
    ask.add_argument("out", nargs="?", type=Path, default=Path(assets) / "art/pieces" if assets else None)
    ask.add_argument("--only", nargs="+", default=None)
    args = ask.parse_args()
    if args.out is None:
        ask.error("name a directory or set ASHFALL_ASSETS")
    out = args.out.expanduser().resolve()
    if out.is_relative_to(ROOT):
        ask.error("the output is bought art and never goes inside the repo")
    began, table, book = time.monotonic(), {r["id"]: r for r in rows()}, recipes()
    order = in_order(args.only or [i for i in table if i in book or i in forms.FORMS], book)
    manifest = write(out, table, order, book, kit.TF)
    file = out / "manifest.json"
    kept: dict[str, Row] = json.loads(file.read_text()) if args.only and file.exists() else {}
    file.write_text(json.dumps(kept | manifest, indent=1, sort_keys=True) + "\n")
    print(f"event=pieces_built pieces={len(manifest)} states={sum(len(p['states']) for p in manifest.values())} "
          f"seconds={time.monotonic() - began:.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
