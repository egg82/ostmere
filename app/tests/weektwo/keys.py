"""The key each chapter's saved end is stored under (ends.py): a hash of what that chapter's play reads, so a change to
one chapter re-keys it and the chapters after it, and leaves the ones before it on the keys they had; a chapter added at
the end leaves every earlier key alone.

key(c) = hash(SHARED, own(c), key(the chapter before c)). SHARED is what every chapter's play reads: the engine, the
opening's loader and shared data, the play code every chapter runs and the part of beats.yaml no chapter owns. own(c) is
what only c's play adds: its row of REGISTRY, its chapter files (a day's toml), its moves (the file its play code lives
in), the target days its blocks of beats.yaml give and its share of the rules' shape (below); week one's own is its tomls
and the players' code with the files it reads. Chaining the key before makes a later chapter's key cover every earlier
chapter's inputs. The chapters' order is data (REGISTRY here, ashfall_app/rules/days/order.toml for the loader), so a new
chapter is a row in each and edits no file every chapter reads.

The play code is what PLAY and the moves import, followed import by import (`imported`): tools/chapter_saves.py plays every
saved end through tests/weektwo/routes.py, which reads each chapter's moves from REGISTRY, so a module nothing there imports
cannot change a play. The checks and readouts that read a play (verdicts, counters of a chapter's steps, reports, the rebased
replay) are imported only by tests and the readings, so editing one re-keys nothing; a module the play does import is play
code, whatever its directory. `derived` is the second key the files written from a saved end carry in their names: the
heavy-step readings and the rebased saves, re-derived from the kept end, never replayed, when only their own code changes.
`checks` is what the week-two tests read, for CI's pull-request plan (tools/pr_plan.py), which reruns them on the saved
ends when it changed and no key did.

A chapter's share of the shape is the rules with every number masked, ids and structure kept, less the ids later chapters
add (keying/shape.py). A saved end loads under rules that add ids (widen.py), so an id a later chapter adds re-keys no
earlier chapter, and a later chapter that changes the structure of an earlier entity re-keys from the chapter it is through.
A saved end is read under today's rules, so a later chapter's numbers and new ids reach an earlier play only where a later
chapter's content shows inside an earlier span; a full run with an empty cache, which plays every chapter from the start,
is where that is checked.

A file is hashed in the form play reads it in (`form`), so an edit that cannot change play keeps every key: Python as its
syntax tree without comments or lone string statements (docstrings), a toml as its parsed data in file order (a table's
key order can be a dict's order in the rules, so it counts), beats.yaml as what its readers return (keying/beats.py)."""
import ast
import hashlib
import json
import tomllib
from functools import cache
from pathlib import Path
from typing import Any

APP = Path(__file__).resolve().parents[2]
REGISTRY = "tests/weektwo/chapters.toml"
ROWS: tuple[dict[str, Any], ...] = tuple(tomllib.loads((APP / REGISTRY).read_text())["chapter"])
"""One row per chapter with a saved end, in the order their plays build on each other (chapters.toml says what each holds)."""
ORDER = tuple(str(r["name"]) for r in ROWS)
"""Every chapter with a saved end, in the order their plays build on each other ("week1" is week one's)."""
OPENING = "ashfall_app/rules"
DAYS = "days"
LOADER_ORDER = "ashfall_app/rules/days/order.toml"
"""The loader's list of day files: the rows' `days` in order (tests/weektwo/saves/test_chapter_added.py), so each
chapter's own covers its part and no shared digest holds it."""
BEATS = "content/beats.yaml"
"""The one story file the plays read (the pace and the level gates); the rest of content/ is read by tests that play nothing."""
PLAY = ("tests/weektwo/routes.py",)
"""Where every saved end's play starts (tools/chapter_saves.py plays through routes.played and routes.play_on)."""
DRIVER = "tools/chapter_saves.py"
"""How the saved ends are played and written (the hash seed, the order a link plays in): hashed as a file, not followed,
since it also imports the readings' and the rebased saves' code."""
DERIVED = {"readings": ("tests/weektwo/verdicts.py",), "rebased": ("tests/weektwo/rebased.py",)}
"""What each kind of file written from a saved end is derived by, beside the play (tools/chapter_saves.py)."""
CHECKS = "tests/weektwo"
"""The week-two tests, whose imports `checks` follows."""
PACKAGES = ("ashfall_app", "tests", "tools")
"""The top-level packages under app/ an import is followed into; any other import is the standard library or a dependency."""
WEEK_ONE_CODE = ("tests/dayone", "tests/daytwo", "tests/daythree", "tests/weekone", "tests/rules/play")
"""Where week one's play code lives: the play code under these is week one's own (`own_files`), not SHARED."""
WEEK_ONE_READS = ("tests/dayone/human/human_thresholds.toml", "client/src/game/story/arrivals.ts",
                  "client/src/game/story/reading.ts", "client/src/game/book/chronicle.ts")
"""What the players' code reads besides its own code: human.thresholds, and arrival_rules' regexes over the page's source."""
MOVES = {str(r["name"]): str(r["moves"]) for r in ROWS if "moves" in r}
"""The file each chapter's moves live in (tests/weektwo/routes.py DAYS)."""
DAY_FILES = {str(r["name"]): tuple(str(d) for d in r["days"]) for r in ROWS}
"""Each chapter's toml files in the opening (schema.CHAPTERS)."""


_imports: dict[tuple[Path, bytes], tuple[str, ...]] = {}
"""Each file's imported module names, by its path under APP and the sha256 of its bytes: following imports parses a module
once, and a copy of the tree (a test's) shares what the tree it copies parsed."""


@cache
def imports_of(f: Path) -> tuple[str, ...]:
    """The modules `f` imports, anywhere in it (a function's own import counts): `from a.b import c` names a.b and a.b.c,
    since c may be a module. Read once until `clear`."""
    raw = f.read_bytes()
    seen = (f.relative_to(APP), hashlib.sha256(raw).digest())
    if seen not in _imports:
        names: list[str] = []
        for node in ast.walk(ast.parse(raw.decode())):
            if isinstance(node, ast.Import):
                names += [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                base = ".".join([*f.parents[node.level - 1].relative_to(APP).parts, *([node.module] if node.module else [])]) \
                    if node.level else str(node.module)
                names += [base, *(f"{base}.{a.name}" for a in node.names)]
        _imports[seen] = tuple(names)
    return _imports[seen]


@cache
def module_file(name: str) -> Path | None:
    """The file under APP that module `name` is, or None for a module outside PACKAGES or a name that is no module."""
    if name.split(".")[0] not in PACKAGES:
        return None
    path = APP.joinpath(*name.split("."))
    return next((f for f in (path.with_suffix(".py"), path / "__init__.py") if f.is_file()), None)


def imported(entries: tuple[str, ...]) -> list[Path]:
    """`entries` (files under APP) and every module under APP they import, followed through what those import, sorted."""
    return list(_followed(entries))


@cache
def _followed(entries: tuple[str, ...]) -> tuple[Path, ...]:
    seen: set[Path] = set()
    named: set[str] = set()
    todo = [APP / e for e in entries]
    while todo:
        f = todo.pop()
        if f in seen:
            continue
        seen.add(f)
        for name in imports_of(f):
            parts = name.split(".")
            wanted = {".".join(parts[:i]) for i in range(1, len(parts) + 1)} - named
            named |= wanted
            todo += [m for n in wanted if (m := module_file(n))]
    return tuple(sorted(seen))


@cache
def play_files() -> list[Path]:
    """The play code: PLAY, every chapter's moves and what they import."""
    return imported((*PLAY, *sorted(set(MOVES.values()))))


@cache
def week_one_roots() -> tuple[str, ...]:
    return tuple(str(APP / e) for e in WEEK_ONE_CODE)


def week_one_code(f: Path) -> bool:
    name = str(f)
    return any(name == root or name.startswith(root + "/") for root in week_one_roots())


class _Unsaid(ast.NodeTransformer):
    """Drops every statement that is a lone string: a docstring, or one documenting the line above it."""

    def visit_Expr(self, node: ast.Expr) -> ast.Expr | None:
        return None if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str) else node


def python_form(source: str) -> str:
    """`source`'s syntax tree with no positions, comments or lone string statements: what running it can depend on (only
    a docstring's `__doc__` reads one, and no play does)."""
    return ast.dump(_Unsaid().visit(ast.parse(source)))


def toml_form(source: str) -> str:
    return json.dumps(tomllib.loads(source), default=repr)


FORMS = {".py": python_form, ".toml": toml_form}
_formed: dict[tuple[str, bytes], bytes] = {}
"""Each form made, by kind and the sha256 of the bytes it was made from: parsing is the slow part of a key."""


def form(f: Path) -> bytes:
    raw = f.read_bytes()
    make = FORMS.get(f.suffix)
    if make is None:
        return raw
    seen = (f.suffix, hashlib.sha256(raw).digest())
    if seen not in _formed:
        _formed[seen] = make(raw.decode()).encode()
    return _formed[seen]


def digest(files: list[Path]) -> str:
    h = hashlib.sha256()
    for f in files:
        h.update(str(f.relative_to(APP.parent)).encode() + b"\0" + form(f))
    return h.hexdigest()


@cache
def shapes() -> dict[str, str]:
    """Each chapter's share of the rules' shape (keying/shape.py), by the last day file it is through."""
    from tests.weektwo.keying.shape import shapes as of_rules
    return of_rules({c: APP / OPENING / DAYS / f"{DAY_FILES[c][-1]}.toml" for c in ORDER})


def beats_text() -> str:
    return (APP.parent / BEATS).read_text()


def owned_blocks() -> set[str]:
    return {str(b) for r in ROWS for b in r.get("beats", ())}


@cache
def moves_files() -> frozenset[Path]:
    return frozenset(APP / m for m in set(MOVES.values()))


def shared_files() -> list[Path]:
    own = {f"{APP / OPENING / DAYS / name}.toml" for names in DAY_FILES.values() for name in names} | {str(APP / LOADER_ORDER)}
    engine = sorted((APP / "ashfall_app/engine").rglob("*.py"))
    opening = sorted(f for f in (APP / OPENING).rglob("*") if f.suffix in (".py", ".toml") and str(f) not in own)
    whole = set(engine) | set(opening)
    play = [f for f in play_files() if f not in moves_files() and f not in whole and not week_one_code(f)]
    return [*engine, *opening, *play, APP / DRIVER]


@cache
def shared() -> str:
    from tests.weektwo.keying.beats import shared_form
    beats = shared_form(beats_text(), owned_blocks())
    return hashlib.sha256((digest(shared_files()) + beats).encode()).hexdigest()


def own_files(chapter: str) -> list[Path]:
    """`chapter`'s tomls and moves, with any other chapter's moves file its moves import (that file's chapter covers it
    only from there on)."""
    toml = [APP / OPENING / DAYS / f"{name}.toml" for name in DAY_FILES[chapter]]
    if chapter == "week1":
        return [*toml, *(f for f in play_files() if week_one_code(f)), *(APP / f for f in WEEK_ONE_READS)]
    moves = APP / MOVES[chapter]
    return [*toml, moves, *(f for f in moves_imported(MOVES[chapter]) if f != moves)]


@cache
def moves_imported(moves: str) -> list[Path]:
    """The moves files `moves` imports, itself included."""
    return [f for f in imported((moves,)) if f in moves_files()]


@cache
def own(chapter: str) -> str:
    """What only `chapter`'s play adds to the shared inputs: its row, its files, its target days and its shape."""
    from tests.weektwo.keying.beats import chapter_form
    row = next(r for r in ROWS if r["name"] == chapter)
    beats = chapter_form(beats_text(), [str(b) for b in row.get("beats", ())])
    parts = (json.dumps(row, sort_keys=True), digest(own_files(chapter)), beats, shapes()[chapter])
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()


def before(chapter: str) -> str | None:
    i = ORDER.index(chapter)
    return ORDER[i - 1] if i else None


@cache
def key(chapter: str) -> str:
    """16 hex: the inputs `chapter`'s saved end depends on, those of every chapter before it included."""
    back = before(chapter)
    parts = (shared(), own(chapter), key(back) if back else "")
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()[:16]


@cache
def derived(kind: str) -> str:
    """12 hex: the code a `kind` of file written from a saved end is derived by (DERIVED, and the driver that writes it),
    which a file of that kind carries in its name (ends.py)."""
    return digest([*imported(DERIVED[kind]), APP / DRIVER])[:12]


@cache
def checks() -> str:
    """What the week-two tests read: every module the files under CHECKS import, followed, and their conftest; not the
    test files themselves, since a changed test file is sliced by name (tools/pr_plan.py `files`), nor a chapter's moves,
    which its own chapter's key covers (a new chapter's moves file is no change to the checks)."""
    found = imported(tuple(str(f.relative_to(APP)) for f in sorted((APP / CHECKS).rglob("*.py"))))
    return digest([f for f in found if not f.name.startswith("test_") and f not in moves_files()])


CACHED = (imports_of, module_file, _followed, moves_files, week_one_roots, shapes, play_files, moves_imported, shared, own, key, derived, checks)


def clear() -> None:
    """Forget what was hashed (a test that changes a file)."""
    for f in CACHED:
        f.cache_clear()


if __name__ == "__main__":
    import json
    print(json.dumps({"shared": shared(), "own": {c: own(c) for c in ORDER}, "key": {c: key(c) for c in ORDER},
                      "derived": {k: derived(k) for k in DERIVED}, "checks": checks()}))
