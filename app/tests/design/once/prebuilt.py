"""One compile of the real sheets, written before pytest starts and read by every process after it, so no test's set-up
compiles them under the hang guard. CI's `tests` shards write it in a step of their own.

    python -m tests.design.once.prebuilt   # from app/

The file's first line is the key of what made it: the sheets, the code that compiles them and the Python. Under any other
key it is not read, and the reader compiles. A pickle and not the game's own file, which takes three times as long to read;
only this writes it, into a folder git ignores."""
import pickle
import sys
import time
from functools import cache
from hashlib import sha256
from pathlib import Path

from ashfall_app.catalogue_file import CATALOGUE
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.build import compile_found, digest
from tools.compile_sheets import SHEETS, tables

APP = Path(__file__).resolve().parents[3]
PREBUILT = CATALOGUE.with_name("tests-catalogue.pickle")


@cache
def files() -> dict[str, str]:
    sheets = {str(p.relative_to(SHEETS)): p.read_text(encoding="utf-8") for p in SHEETS.rglob("*.json*")}
    return sheets | tables()


def key(sheets: dict[str, str], app: Path = APP) -> str:
    code = [*(app / "ashfall_app").rglob("*.py"), app / "tools" / "compile_sheets.py", app / "tests" / "design" / "once" / "prebuilt.py"]
    return digest(sheets | {f"code:{p.relative_to(app).as_posix()}:{sha256(p.read_bytes()).hexdigest()}": "" for p in code}
                  | {f"python:{sys.version}": ""})


def read(sheets: dict[str, str], at: Path = PREBUILT) -> Catalogue | None:
    """None when there is no file, or other sheets or other code made it."""
    if not at.exists():
        return None
    with at.open("rb") as held:
        return pickle.load(held) if held.readline() == f"{key(sheets)}\n".encode() else None


def main() -> None:
    """Sheets with a fault are not written: the tests compile them and say what is wrong."""
    began = time.monotonic()
    made, problems = compile_found(files())
    if not problems:
        PREBUILT.parent.mkdir(parents=True, exist_ok=True)
        PREBUILT.write_bytes(f"{key(files())}\n".encode() + pickle.dumps(made))
    print(f"event=prebuilt written={str(not problems).lower()} files={len(files())} faults={len(problems)}"
          f" seconds={time.monotonic() - began:.1f}")


if __name__ == "__main__":
    main()
