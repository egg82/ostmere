"""Compile the sheets to the one file the game loads (ashfall_app/catalogue_file.py). Needs only the standard library.

    python -m tools.compile_sheets [SHEETS] [OUT] [PIECES]   # from app/; content/reset/sheets to ashfall_app/build/catalogue.jsonl

PIECES is the folder (tools/scene/pieces) of the art's tables, packed in with the sheets: which state shows each pose and each
scene record, and which file shows a state.

Exits 1 with every fault, and writes nothing, when the sheets don't compile.
"""
import sys
from pathlib import Path

from ashfall_app.catalogue_file import CATALOGUE
from ashfall_app.design.catalogue import CatalogueError
from ashfall_app.design.codec import dump
from ashfall_app.design.compile.build import compile_sheets

SHEETS = Path(__file__).resolve().parents[2] / "content" / "reset" / "sheets"
PIECES = Path(__file__).resolve().parents[2] / "tools" / "scene" / "pieces"
TABLES = ("poses.jsonl", "scenes.jsonl", "files.jsonl")


def tables(pieces: Path = PIECES) -> dict[str, str]:
    return {name: (pieces / name).read_text(encoding="utf-8") for name in TABLES}


def main(args: list[str]) -> int:
    sheets = Path(args[0]) if args else SHEETS
    out = Path(args[1]) if len(args) > 1 else CATALOGUE
    files = {str(p.relative_to(sheets)): p.read_text(encoding="utf-8") for p in sorted(sheets.rglob("*.json*"))}
    if not files:
        print(f"{sheets}: no sheets", file=sys.stderr)
        return 1
    files |= tables(Path(args[2]) if len(args) > 2 else PIECES)
    released = (sheets.parent / "released.jsonl").read_text(encoding="utf-8")
    try:
        text = dump(compile_sheets(files, released))
    except CatalogueError as fault:
        print(*fault.problems, f"{len(fault.problems)} faults, nothing written", sep="\n", file=sys.stderr)
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"{len(files)} files compiled to {out}, {len(text.encode()) / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
