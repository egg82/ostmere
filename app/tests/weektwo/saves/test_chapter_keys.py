"""A chapter's saved end is keyed by what its play reads (keys.py): a change to an earlier chapter re-keys every later one, a
change to a later chapter leaves every earlier key alone, and a change to what every chapter reads re-keys them all. The
tests change a copy of the files the keys read and compare keys, so a missed input is a key that stays equal; and an edit
that cannot change play (a comment, a docstring, a toml's layout) changes no key."""
import ast
import functools
import re
import shutil
from collections.abc import Callable, Generator
from pathlib import Path
from typing import Any

import pytest

from ashfall_app.rules.schema import CHAPTERS as CHAPTER_FILES
from tests.weektwo import ends, keys
from tests.weektwo.routes import BEFORE, DAYS, SAVED

ORDER = keys.ORDER
COPIED = ("ashfall_app/engine", "ashfall_app/rules", "tests/dayone", "tests/daytwo", "tests/daythree", "tests/weekone",
          "tests/weektwo", "tests/weekfive", "tools/chapter_saves.py", "tests/rules/play", "client/src/game/story",
          "client/src/game/book")


@pytest.fixture(scope="module")
def copied(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The files the keys read, copied once; a test that edits one puts it back (`tree`)."""
    root = tmp_path_factory.mktemp("keyed")
    app = root / "app"
    (root / "content").mkdir()
    shutil.copy(keys.APP.parent / keys.BEATS, root / keys.BEATS)
    for entry in COPIED:
        src = keys.APP / entry
        dst = app / entry
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "captured"))
        else:
            shutil.copy(src, dst)
    return root


@pytest.fixture
def tree(copied: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[Path, None, None]:
    """The copy, with the keys read from it and the shapes held fixed (test_chapter_added); an edit a test makes is undone
    at its end. The keys cache is a fresh one for the copy, so the real tree's hashes survive for the tests after."""
    fresh = tuple(functools.cache(f.__wrapped__) for f in keys.CACHED)
    for f in fresh:
        monkeypatch.setattr(keys, f.__name__, f)
    monkeypatch.setattr(keys, "CACHED", fresh)
    monkeypatch.setattr(keys, "APP", copied / "app")
    monkeypatch.setattr(keys, "shapes", lambda: {c: "shape" for c in ORDER})
    yield copied
    for path, text in EDITED.items():
        path.write_bytes(text)
        assert path.read_bytes() == text
    EDITED.clear()


EDITED: dict[Path, bytes] = {}
"""The files this test has edited, as they were: put back when it ends."""
PRISTINE: dict[str, Any] = {}
"""The keys, and the derived and checks keys, of the copied files before any edit: the same for every test (a key names a file
by its path under the tree), so the first test to ask computes them and the rest read them."""


def put(path: Path, text: str) -> None:
    EDITED.setdefault(path, path.read_bytes())
    path.write_text(text)


def all_keys() -> dict[str, str]:
    keys.clear()
    return {c: keys.key(c) for c in ORDER}


def keys_before(tree: Path) -> dict[str, str]:
    """`tree`'s keys: those of the files as copied, shared, until the test edits `tree`."""
    if EDITED:
        return all_keys()
    if "keys" not in PRISTINE:
        PRISTINE["keys"] = all_keys()
    return dict(PRISTINE["keys"])


ADDED = {".py": "\nEDITED = 1\n", ".toml": "\nedited = 1\n", ".yaml": "\nedited:\n  - {id: ZZ1, target_day: 1}\n", ".ts": "\n// edited\n"}
"""An addition play can read, per kind (the page's source is hashed raw, so a comment counts there; beats.yaml by its readers)."""


def after_editing(tree: Path, entry: str, edit: Callable[[str], str] | None = None) -> tuple[dict[str, str], dict[str, str]]:
    before = keys_before(tree)
    path = tree / entry if entry.startswith("content") else tree / "app" / entry
    text = path.read_text()
    edited = edit(text) if edit else text + ADDED[path.suffix]
    assert edited != text, "the edit changed nothing"
    put(path, edited)
    return before, all_keys()


def changed(before: dict[str, str], after: dict[str, str]) -> list[str]:
    assert before.keys() == after.keys() and len(before) == len(ORDER)
    return [c for c in ORDER if before[c] != after[c]]


@pytest.mark.parametrize("chapter", ORDER[1:])
def test_a_changed_chapter_file_re_keys_it_and_every_chapter_after_and_none_before(tree: Path, chapter: str):
    toml = f"ashfall_app/rules/days/{keys.DAY_FILES[chapter][0]}.toml"
    before, after = after_editing(tree, toml)
    assert changed(before, after) == list(ORDER[ORDER.index(chapter):])


def test_week_ones_chapter_files_and_players_re_key_everything(tree: Path):
    for entry in ("ashfall_app/rules/days/week_one/day_three.toml", "tests/dayone/player/player.py", "tests/weekone/routes.py"):
        before, after = after_editing(tree, entry)
        assert changed(before, after) == list(ORDER), entry


@pytest.mark.parametrize("entry", ["tests/dayone/human/human_thresholds.toml", "client/src/game/story/arrivals.ts",
                                   "client/src/game/story/reading.ts", "client/src/game/book/chronicle.ts",
                                   "tests/rules/play/playthrough.py", "tests/rules/play/routes.py",
                                   "tests/rules/play/afterend.py"])
def test_what_the_players_read_beyond_their_directories_re_keys_everything(tree: Path, entry: str):
    before, after = after_editing(tree, entry)
    assert changed(before, after) == list(ORDER), entry


def test_a_chapters_moves_re_key_the_chapters_that_file_holds_and_those_after(tree: Path):
    before, after = after_editing(tree, "tests/weektwo/weekfour.py")
    assert changed(before, after) == list(ORDER[ORDER.index("twentytwo"):])
    before, after = after_editing(tree, "tests/weektwo/content.py")
    assert changed(before, after) == list(ORDER[1:])


@pytest.mark.parametrize("entry", ["ashfall_app/engine/core/api.py", "ashfall_app/rules/schema.py",
                                   "ashfall_app/rules/opening.toml", "ashfall_app/rules/prestige.toml",
                                   "tests/weektwo/routes.py", "tools/chapter_saves.py", "content/beats.yaml"])
def test_what_every_chapter_reads_re_keys_every_chapter(tree: Path, entry: str):
    before, after = after_editing(tree, entry)
    assert changed(before, after) == list(ORDER), entry


def test_a_changed_shape_re_keys_every_chapter(tree: Path, monkeypatch: pytest.MonkeyPatch):
    before = all_keys()
    monkeypatch.setattr(keys, "shapes", lambda: {c: "another shape" for c in ORDER})
    assert changed(before, all_keys()) == list(ORDER)


def test_a_test_file_is_not_an_input(tree: Path):
    before, after = after_editing(tree, "tests/weektwo/saves/test_weektwo_saved.py")
    assert changed(before, after) == []


def derived_and_checks() -> tuple[dict[str, str], str]:
    keys.clear()
    return {k: keys.derived(k) for k in keys.DERIVED}, keys.checks()


def derived_and_checks_before(tree: Path) -> tuple[dict[str, str], str]:
    """`tree`'s derived and checks keys: those of the files as copied, shared, until the test edits `tree`."""
    if EDITED:
        return derived_and_checks()
    if "derived" not in PRISTINE:
        PRISTINE["derived"] = derived_and_checks()
    derived, checks = PRISTINE["derived"]
    return dict(derived), checks


CHECKS_ONLY: dict[str, set[str]] = {"tests/weektwo/verdicts.py": {"readings", "rebased"}, "tests/weektwo/rebased.py": {"rebased"},
               "tests/weektwo/report.py": set(), "tests/weektwo/pacing.py": set(),
               "tests/weektwo/checks/pastedge.py": set(), "tests/dayone/checks/checks.py": {"readings", "rebased"},
               "tests/daytwo/checks/checks.py": {"readings", "rebased"}, "tests/weekfive/spans.py": set()}
"""A check or readout, and the derived files (keys.derived) it re-derives: the readings and the rebased saves are written
by what verdicts.py imports, and the rebased replay also by rebased.py."""


@pytest.mark.parametrize("entry", sorted(CHECKS_ONLY))
def test_a_change_to_a_check_or_readout_re_keys_nothing_and_re_derives_only_what_reads_it(tree: Path, entry: str):
    derived, checks = derived_and_checks_before(tree)
    before, after = after_editing(tree, entry)
    now, checks_now = derived_and_checks()
    assert changed(before, after) == [], entry
    assert {k for k in derived if derived[k] != now[k]} == CHECKS_ONLY[entry], entry
    assert checks_now != checks, "the pull request's plan reruns the checks (tools/pr_plan.py)"


@pytest.mark.parametrize(("entry", "first"), [("tests/dayone/player/policy.py", "week1"), ("tests/daytwo/play/policy.py", "week1"),
                                              ("tests/weekfive/policy.py", "week1"), ("tests/weekfive/reads.py", "week1"),
                                              ("tests/weektwo/policy.py", "week1"), ("tests/weektwo/counters.py", "week1"),
                                              ("tests/weektwo/weekseven.py", "fortythree")])
def test_a_change_to_a_players_decisions_re_keys_from_the_first_chapter_it_plays(tree: Path, entry: str, first: str):
    """A chapter's own moves re-key from it on; play code every chapter shares (week one's players, the policies the moves
    are built from, the step counter a policy reads) re-keys every chapter."""
    before, after = after_editing(tree, entry)
    assert changed(before, after) == list(ORDER[ORDER.index(first):]), entry


def test_a_check_the_play_starts_to_import_is_play_code(tree: Path):
    """The play code is followed import by import, so a module joins the keys when play code first imports it."""
    before, after = after_editing(tree, "tests/weektwo/pacing.py")
    assert changed(before, after) == []
    after_editing(tree, "tests/weektwo/weekseven.py", lambda text: text + "\nfrom tests.weektwo import pacing\n")
    before, after = after_editing(tree, "tests/weektwo/pacing.py")
    assert changed(before, after) == list(ORDER)


def test_relative_imports_are_followed(tree: Path):
    found = keys.imported(("ashfall_app/rules/schema.py",))
    assert len(found) > 1 and all(keys.APP / "ashfall_app" in f.parents for f in found)


def test_the_keys_name_every_file_that_makes_a_chapter_and_every_chapter_has_files():
    assert len(keys.shared_files()) > 100
    assert all(keys.own_files(c) and all(f.is_file() for f in keys.own_files(c)) for c in ORDER)
    named = {f"{name}.toml" for names in keys.DAY_FILES.values() for name in names} | {"prestige.toml", "phase_pays.toml"}
    days = keys.APP / keys.OPENING / keys.DAYS
    merged = {p.relative_to(days).as_posix() if days in p.parents else p.name for p in CHAPTER_FILES}
    assert named == merged, "a chapter file merged by schema.CHAPTERS that no chapter's key reads"


def test_the_chapters_the_keys_order_are_the_ones_the_plays_build_on():
    assert {c: keys.before(c) for c in ORDER[1:]} == BEFORE
    assert set(SAVED) <= set(ORDER) and set(DAYS) == set(ORDER[1:])
    for chapter, play in DAYS.items():
        assert play.__code__.co_filename.endswith(keys.MOVES[chapter]), chapter


def at(text: str, node: ast.expr, new: str) -> str:
    """`text` with one-line `node`'s source replaced by `new`."""
    lines = text.splitlines(keepends=True)
    line = lines[node.lineno - 1]
    lines[node.lineno - 1] = line[:node.col_offset] + new + line[node.end_col_offset:]
    return "".join(lines)


def first(text: str, keep: Callable[[ast.AST], bool]) -> ast.expr:
    """The first one-line expression in `text` that `keep` takes."""
    found = [n for n in ast.walk(ast.parse(text)) if isinstance(n, ast.expr) and n.lineno == n.end_lineno and keep(n)]
    assert found, "nothing to edit"
    return min(found, key=lambda n: (n.lineno, n.col_offset))


def docstring(home: ast.AST) -> ast.Constant | None:
    body = getattr(home, "body", None)
    if isinstance(home, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and body \
            and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
        return body[0].value
    return None


def reworded(text: str, doc: ast.Constant | None) -> str:
    """`text` with a word added at the start of docstring `doc`."""
    assert doc is not None, "no docstring there"
    lines = text.splitlines(keepends=True)
    line, col = lines[doc.lineno - 1], doc.col_offset + 3
    assert line[doc.col_offset:col] in ('"""', "'''"), line
    lines[doc.lineno - 1] = line[:col] + "Reworded. " + line[col:]
    return "".join(lines)


def module_doc(text: str) -> str:
    return reworded(text, docstring(ast.parse(text)))


def function_doc(text: str) -> str:
    docs = [d for n in ast.walk(ast.parse(text)) if isinstance(n, ast.FunctionDef) and (d := docstring(n))]
    return reworded(text, docs[0] if docs else None)


def commented(text: str) -> str:
    """`text` with a comment after the module's first statement past its docstring, and one closing the file."""
    code = ast.parse(text).body[1]
    lines = text.splitlines(keepends=True)
    lines[code.lineno - 1] = lines[code.lineno - 1].rstrip("\n") + "  # a comment\n"
    return "".join(lines) + "\n# a closing comment\n"


def toml_commented(text: str) -> str:
    return re.sub(r"^(\w+ = .*)$", r"\1  # a comment", text, count=1, flags=re.M) + "\n# a closing comment\n"


def spaced(text: str) -> str:
    return text.replace(" = ", "   =   ") + "\n# a comment\n"


@pytest.mark.parametrize(("entry", "edit"), [
    ("ashfall_app/engine/core/api.py", commented), ("ashfall_app/engine/core/api.py", module_doc),
    ("ashfall_app/rules/schema.py", function_doc), ("tests/weektwo/content.py", commented),
    ("tests/weektwo/weekfive.py", function_doc), ("tests/dayone/player/player.py", module_doc),
    ("ashfall_app/rules/days/week_two/day_nine.toml", toml_commented),
    ("ashfall_app/rules/opening.toml", spaced)])
def test_an_edit_play_cannot_read_re_keys_nothing(tree: Path, entry: str, edit: Callable[[str], str]):
    before, after = after_editing(tree, entry, edit)
    assert changed(before, after) == [], entry


def bumped(text: str) -> str:
    n = first(text, lambda c: isinstance(c, ast.Constant) and type(c.value) is int)
    assert isinstance(n, ast.Constant) and isinstance(n.value, int)
    return at(text, n, str(n.value + 1))


def flipped(text: str) -> str:
    n = first(text, lambda c: isinstance(c, ast.Compare) and len(c.ops) == 1 and isinstance(c.ops[0], ast.Lt))
    return at(text, n, ast.unparse(n).replace(" < ", " <= ", 1))


def respelt(text: str) -> str:
    """A string that is no lone statement (a docstring is one) spelt with one more letter."""
    lone = {(s.value.lineno, s.value.col_offset) for s in ast.walk(ast.parse(text)) if isinstance(s, ast.Expr)}
    n = first(text, lambda c: isinstance(c, ast.Constant) and isinstance(c.value, str) and bool(c.value)
              and (c.lineno, c.col_offset) not in lone)
    assert isinstance(n, ast.Constant) and isinstance(n.value, str)
    return at(text, n, repr(n.value + "x"))


def a_value_changed(text: str) -> str:
    found = re.search(r"^\w+ = (\d+)$", text, re.M)
    assert found is not None, "no number to change"
    return text[:found.start(1)] + str(int(found.group(1)) + 1) + text[found.end(1):]


@pytest.mark.parametrize(("entry", "edit"), [
    ("ashfall_app/engine/core/api.py", bumped), ("ashfall_app/engine/core/rules.py", flipped),
    ("ashfall_app/rules/schema.py", respelt), ("tests/weektwo/content.py", bumped), ("tests/weektwo/content.py", respelt),
    ("ashfall_app/rules/opening.toml", a_value_changed), ("ashfall_app/rules/days/week_two/day_nine.toml", a_value_changed)])
def test_a_one_token_change_play_can_read_re_keys(tree: Path, entry: str, edit: Callable[[str], str]):
    before, after = after_editing(tree, entry, edit)
    assert changed(before, after), entry


def test_the_rebased_saves_stamp_reads_the_engine_as_the_keys_do(tree: Path, monkeypatch: pytest.MonkeyPatch):
    """A comment in the engine keeps the keys, so it must keep the rebased saves' stamp too (rebased.inputs)."""
    monkeypatch.setattr(ends, "APP", tree / "app")
    path = tree / "app" / "ashfall_app/engine/core/api.py"
    first_digest = ends.engine_digest()
    put(path, commented(module_doc(path.read_text())))
    assert ends.engine_digest() == first_digest
    put(path, bumped(path.read_text()))
    assert ends.engine_digest() != first_digest


def test_a_tomls_key_order_counts():
    """A table's keys load in file order, and a rules dict (while_running, lane_labels) keeps that order."""
    assert keys.toml_form("[t]\na = 1\nb = 2\n") != keys.toml_form("[t]\nb = 2\na = 1\n")
    assert keys.toml_form("[t]\na = 1 # x\nb  =  2\n") == keys.toml_form("[t]\na = 1\nb = 2\n")
