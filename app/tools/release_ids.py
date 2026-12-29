"""Add what the sheets hold by name today to content/reset/released.jsonl (EN77), for the commit that releases them.

    python -m tools.release_ids LAST [SHEETS]   # from app/. LAST is the last stretch that release opens, such as i-7

It only adds rows. Exits 1 and writes nothing when the sheets don't compile against the file as it is.
"""
import sys
from pathlib import Path

from ashfall_app.design.catalogue import CatalogueError
from ashfall_app.design.compile.build import compile_sheets
from ashfall_app.design.compile.released import added
from ashfall_app.design.ids import StretchId
from tools.compile_sheets import SHEETS, tables


def main(args: list[str]) -> int:
    if not args:
        print("name the last stretch the release opens", file=sys.stderr)
        return 1
    sheets = Path(args[1]) if len(args) > 1 else SHEETS
    file = sheets.parent / "released.jsonl"
    files = {str(p.relative_to(sheets)): p.read_text(encoding="utf-8") for p in sorted(sheets.rglob("*.json*"))} | tables()
    text = file.read_text(encoding="utf-8")
    try:
        made = compile_sheets(files, text)
    except CatalogueError as fault:
        print(*fault.problems, f"{len(fault.problems)} faults, nothing written", sep="\n", file=sys.stderr)
        return 1
    last = StretchId(args[0])
    if last not in {s.id for s in made.stretches}:
        print(f"{last}: no such stretch", file=sys.stderr)
        return 1
    new = added(text, made, last)
    file.write_text(new, encoding="utf-8")
    print(f"{file}: {len(new.splitlines()) - len(text.splitlines())} ids added, {len(new.splitlines())} in all")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
