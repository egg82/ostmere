"""The key each chapter's saved end is stored under (ends.py): a hash of what that chapter's play reads, so a change to
one chapter re-keys it and the chapters after it, and leaves the ones before it on the keys they had.

key(c) = hash(SHARED, own(c), key(the chapter before c)). SHARED is what every chapter's play reads: the engine, the
opening's loader and shared data, the code that plays every chapter, and SHAPE (below). own(c) is what only c's play
adds: its chapter file (a day's toml) and its moves (the file its play code lives in); week one's own is its tomls and the
players' code with the files it reads. Chaining the key before makes a later chapter's key cover every earlier chapter's inputs.

SHAPE is the rules with every number masked, ids and structure kept. A save is a state shaped by the rules it was played
under, and loads only under rules of the same shape (a store a later chapter adds is a KeyError in an earlier save), so a
change that adds, removes or renames anything declared re-keys every chapter, while one that only changes a number in a
later chapter's file leaves the earlier ends alone. A saved end is read under today's rules, so a later chapter's numbers
reach an earlier play only where a later chapter's content shows inside an earlier span; the nightly run, which plays
every chapter from the start, is where that is checked.

A file is hashed in the form play reads it in (`form`), so an edit that cannot change play keeps every key: Python as its
syntax tree without comments or lone string statements (docstrings), a toml as its parsed data in file order (a table's
key order can be a dict's order in the rules, so it counts). beats.yaml stays raw: the plays read it by regex over its text,
where a blank line ends a section (tests/daytwo/readouts/abs_band.py)."""
import ast
import hashlib
import json
import tomllib
from dataclasses import fields, is_dataclass
from enum import Enum
from functools import cache
from pathlib import Path
from typing import Any

ORDER = ("week1", "eight", "nine", "eleven", "twelve", "fifteen", "sixteen", "eighteen", "nineteen", "twentytwo",
         "twentythree", "twentyfive", "twentyseven", "twentynine", "thirty", "thirtyone", "thirtythree",
         "thirtysix", "thirtyseven", "thirtyeight", "thirtynine", "fortythree", "fortyfour", "fortyfive",
         "fortysix", "fifty", "fiftyone", "fiftytwo", "fiftythree")
"""Every chapter with a saved end, in the order their plays build on each other ("week1" is week one's)."""
APP = Path(__file__).resolve().parents[2]
OPENING = "ashfall_app/rules"
DAYS = "days"
BEATS = "content/beats.yaml"
"""The one story file the plays read (the pace and the level gates); the rest of content/ is read by tests that play nothing."""
WEEK_ONE_CODE = ("tests/dayone", "tests/daytwo", "tests/daythree", "tests/weekone", "tests/rules/play/playthrough.py",
                 "tests/rules/play/routes.py", "tests/rules/play/afterend.py")
WEEK_ONE_READS = ("tests/dayone/human/human_thresholds.toml", "client/src/game/story/arrivals.ts",
                  "client/src/game/story/reading.ts", "client/src/game/book/chronicle.ts")
"""What the players' code reads besides its own code: human.thresholds, and arrival_rules' regexes over the page's source."""
WEEK_FIVE_CODE = "tests/weekfive"
"""The week-five policies every week-five chapter's moves read (tests/weektwo/weekfive.py)."""
MOVES = {c: "tests/weektwo/content.py" for c in ORDER[1:ORDER.index("twentytwo")]} | \
        {c: "tests/weektwo/weekfour.py" for c in ORDER[ORDER.index("twentytwo"):ORDER.index("twentynine")]} | \
        {c: "tests/weektwo/weekfive.py" for c in ORDER[ORDER.index("twentynine"):ORDER.index("thirtysix")]} | \
        {c: "tests/weektwo/weeksix.py" for c in ORDER[ORDER.index("thirtysix"):ORDER.index("fortythree")]} | \
        {c: "tests/weektwo/weekseven.py" for c in ORDER[ORDER.index("fortythree"):ORDER.index("fifty")]} | \
        {c: "tests/weektwo/weekeight.py" for c in ORDER[ORDER.index("fifty"):]}
"""The file each chapter's moves live in (tests/weektwo/routes.py DAYS)."""
DAY_FILES = {"week1": ("week_one/day_one", "week_one/day_two", "week_one/day_three", "week_one/day_four",
                       "week_one/day_five", "week_one/b7", "week_one/day_six"),
             "eight": ("week_two/day_eight",), "nine": ("week_two/day_nine",), "eleven": ("week_two/day_eleven",),
             "twelve": ("week_two/day_twelve",),
             "fifteen": ("week_three/day_fifteen",), "sixteen": ("week_three/day_sixteen",),
             "eighteen": ("week_three/day_eighteen",), "nineteen": ("week_three/day_nineteen",),
             "twentytwo": ("week_four/day_twenty_two",), "twentythree": ("week_four/day_twenty_three",),
             "twentyfive": ("week_four/day_twenty_five",), "twentyseven": ("week_four/day_twenty_seven",),
             "twentynine": ("week_five/day_twenty_nine",), "thirty": ("week_five/day_thirty",),
             "thirtyone": ("week_five/day_thirty_one",), "thirtythree": ("week_five/day_thirty_three",),
             "thirtysix": ("week_six/day_thirty_six",),
             "thirtyseven": ("week_six/day_thirty_seven",),
             "thirtyeight": ("week_six/day_thirty_eight",),
             "thirtynine": ("week_six/day_thirty_nine",),
             "fortythree": ("week_seven/day_forty_three",),
             "fortyfour": ("week_seven/day_forty_four",),
             "fortyfive": ("week_seven/day_forty_five",),
             "fortysix": ("week_seven/day_forty_six",),
             "fifty": ("week_eight/day_fifty",),
             "fiftyone": ("week_eight/day_fifty_one",),
             "fiftytwo": ("week_eight/day_fifty_two",),
             "fiftythree": ("week_eight/day_fifty_three",)}
"""Each chapter's toml files in the opening (schema.CHAPTERS)."""


def code_files(entry: str) -> list[Path]:
    """The play code under `entry` (a file or a directory), tests excluded: a test file reads a play, it does not make one."""
    found = [APP / entry] if entry.endswith(".py") else sorted((APP / entry).rglob("*.py"))
    return [f for f in found if not (f.name.startswith("test_") or f.name == "conftest.py")]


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


def listed(items: Any) -> list[Any]:
    return list(items)


def masked(obj: Any) -> Any:
    """`obj` as nested lists with every number and flag replaced by its type's name: the rules' structure and ids."""
    if isinstance(obj, (bool, int, float)):
        return type(obj).__name__
    if isinstance(obj, Enum):
        return obj.name
    if is_dataclass(obj) and not isinstance(obj, type):
        return [type(obj).__name__, [[f.name, masked(getattr(obj, f.name))] for f in fields(obj)]]
    if isinstance(obj, dict):
        return sorted(([repr(k), masked(v)] for k, v in listed(obj.items())), key=repr)
    if isinstance(obj, (set, frozenset, tuple, list)):
        found = [masked(x) for x in listed(obj)]
        return found if isinstance(obj, (tuple, list)) else sorted(found, key=repr)
    return obj if obj is None or isinstance(obj, str) else repr(obj)


@cache
def shape_digest() -> str:
    from tests.daythree.play.content import rules3
    return hashlib.sha256(repr(masked(rules3())).encode()).hexdigest()


def shared_files() -> list[Path]:
    own = {f"{APP / OPENING / DAYS / name}.toml" for names in DAY_FILES.values() for name in names}
    opening = sorted(f for f in (APP / OPENING).rglob("*") if f.suffix in (".py", ".toml") and str(f) not in own)
    moves = {APP / m for m in set(MOVES.values())}
    weektwo = [f for f in code_files("tests/weektwo") if f not in moves]
    return [*sorted((APP / "ashfall_app/engine").rglob("*.py")), *opening, *weektwo, *code_files(WEEK_FIVE_CODE),
            *code_files("tools/chapter_saves.py"),
            APP.parent / BEATS]


@cache
def shared() -> str:
    return hashlib.sha256((digest(shared_files()) + shape_digest()).encode()).hexdigest()


def own_files(chapter: str) -> list[Path]:
    toml = [APP / OPENING / DAYS / f"{name}.toml" for name in DAY_FILES[chapter]]
    if chapter == "week1":
        return [*toml, *(f for entry in WEEK_ONE_CODE for f in code_files(entry)), *(APP / f for f in WEEK_ONE_READS)]
    return [*toml, APP / MOVES[chapter]]


@cache
def own(chapter: str) -> str:
    """What only `chapter`'s play adds to the shared inputs: its files' hash."""
    return digest(own_files(chapter))


def before(chapter: str) -> str | None:
    i = ORDER.index(chapter)
    return ORDER[i - 1] if i else None


@cache
def key(chapter: str) -> str:
    """16 hex: the inputs `chapter`'s saved end depends on, those of every chapter before it included."""
    back = before(chapter)
    parts = (shared(), own(chapter), key(back) if back else "")
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()[:16]


CACHED = (shape_digest, shared, own, key)


def clear() -> None:
    """Forget what was hashed (a test that changes a file)."""
    for f in CACHED:
        f.cache_clear()


if __name__ == "__main__":
    import json
    print(json.dumps({"shared": shared(), "own": {c: own(c) for c in ORDER}, "key": {c: key(c) for c in ORDER}}))
