"""A chapter added at the end with its checks changes only its own files, so its pull request plays only its shards
(tests/weektwo/checks/chapter_checks.py, tools/pr_plan.py). The tree is copied and a chapter added as
test_chapter_added.py adds one, then given what a content pull request adds for its checks: a row of the checks' table
and a test module reading the fixtures every chapter gets. In that tree no check, conftest or shard list moves (keys.checks
is the base's), the shard check passes, every test of the new module is in the new chapter's shards, the edge walks move
to them, and the plan slices the new chapter alone."""
import dataclasses
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from tests.weektwo import keys
from tests.weektwo.checks import chapter_checks
from tests.weektwo.keying.trees import snap
from tests.weektwo.saves.test_chapter_added import ADDED, ADDED_DAY, ADDED_MOVES_FILE, add_chapter, copy_tree
from tools import weektwo_shards
from tools.pr_plan import Snap

LAST = keys.ORDER[-1]
LAST_STOP = str(chapter_checks.row(LAST)["hours"][-1])
"""The last chapter today and the beat it stops at."""
ROW = f"""
[[chapter]]
name = "{ADDED}"
lands = ["ZZ1"]
hours = ["{LAST_STOP}", "ZZ1"]
cures_from = "{LAST_STOP}"
shards = ["{ADDED}-sharp", "{ADDED}-whenever", "{ADDED}", "{ADDED}-typical-b", "{ADDED}-whenever-b"]
nightly_only = ["{ADDED}-sharp", "{ADDED}", "{ADDED}-typical-b", "{ADDED}-whenever-b"]
readouts_in = {{ whenever = "{ADDED}-whenever-b" }}
visits_in = "{ADDED}-typical-b"
edge_told = ["t_zz"]
"""
MODULE_PATH = f"tests/weektwo/chapters/weekzz/test_weektwo_{ADDED}.py"
MODULE = f'''import pytest

from tests.weektwo.verdicts import PUSH

pytestmark = [pytest.mark.playthrough]


@pytest.mark.parametrize("{ADDED}_route", PUSH["{ADDED}"], indirect=True)
def test_the_route_plays_it({ADDED}_route):
    assert {ADDED}_route


def test_its_cures(rebased_{LAST}, {ADDED}_cures, two_am_{ADDED}_run, {ADDED}_counts):
    assert {ADDED}_cures == []
'''
"""What a chapter's own test module reads: its route, cures, 2 AM pair and counts fixtures, and the chapter before's
rebased save, none of which any file but its row names."""
Reads = dict[str, tuple[tuple[str, str] | None, str | None]]


def add_checks(tree: Path) -> list[str]:
    """`tree`'s chapter ADDED given its checks; the files that adds or changes."""
    app = tree / "app"
    with (tree / chapter_checks.TABLE_PATH).open("a") as f:
        f.write(ROW)
    (app / MODULE_PATH).parent.mkdir(parents=True)
    (app / MODULE_PATH).write_text(MODULE)
    return [chapter_checks.TABLE_PATH, f"app/{MODULE_PATH}"]


def in_tree(tree: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, *args], cwd=tree / "app", capture_output=True, text=True, check=False,
                          env={**os.environ, "PYTHONPATH": "."})


@pytest.fixture(scope="module")
def base_tree(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return copy_tree(tmp_path_factory.mktemp("base"))


@pytest.fixture(scope="module")
def added(tmp_path_factory: pytest.TempPathFactory, base_tree: Path) -> tuple[Path, list[str]]:
    tree = tmp_path_factory.mktemp("added")
    shutil.copytree(base_tree, tree, dirs_exist_ok=True)
    return tree, add_chapter(tree) + add_checks(tree)


@pytest.fixture(scope="module")
def base(base_tree: Path) -> Snap:
    return snap(base_tree)


READERS = ["tests/weektwo/checks/test_weektwo_goals.py", "tests/weektwo/checks/test_weektwo_past_edge.py",
           "tests/weektwo/readouts/test_weektwo_readouts.py", "tests/weektwo/checks/test_weektwo_rule_subjects.py"]
"""The test files that read every chapter's play: the only ones besides the new module that can place a test in the new
chapter's shards. Collecting these alone skips the rest of week two, which the new chapter changes nothing of."""
COLLECT = """import contextlib, io, json, sys
from ashfall_app.rules import schema

for check in ("check_opening", "check_structure", "check_content", "check_one_time_stated"):
    setattr(schema, check, lambda *args: None)
import pytest
from tools import weektwo_shards as w


class Unresolved:
    missing: list[str] = []

    def pytest_collection_finish(self, session):
        for item in session.items:
            info = item._fixtureinfo
            self.missing += [f"{item.nodeid} {n}" for n in info.names_closure if n not in info.name2fixturedefs and n != "request"]


placer, unresolved = w.Placer(), Unresolved()
with contextlib.redirect_stdout(io.StringIO()):
    collected = pytest.main(["--collect-only", "-q", *w.SELECT, *json.loads(sys.argv[1])], plugins=[placer, unresolved])
picked = {node: w.shard_of(*read) for node, read in placer.placed.items()}
print(json.dumps({"reads": placer.placed, "picked": picked, "shards": list(w.SHARDS),
                  "collected": collected, "unresolved": unresolved.missing}))"""
"""One collection, with the opening's checks off (the test modules' import-time plays load it, and its checks are 2 s a tree
and no part of what is collected), of the new module and the files reading every chapter's play: each test's (play,
`weektwo_shard` marker), the shard it lands in, the shard names and any fixture a test reads that no conftest or module
defines. Not `weektwo_shards.check`, which wants the whole of week two: that collection alone outran the shared-fixture ceiling."""


def collect(tree: Path) -> dict[str, Any]:
    run = in_tree(tree, "-c", COLLECT, json.dumps([MODULE_PATH, *READERS]))
    assert run.returncode == 0, run.stderr[-2000:]
    found: dict[str, Any] = json.loads(run.stdout.splitlines()[-1])
    return found


@pytest.fixture(scope="module")
def now(added: tuple[Path, list[str]]) -> Snap:
    return snap(added[0])


@pytest.fixture(scope="module")
def collected(added: tuple[Path, list[str]]) -> dict[str, Any]:
    return collect(added[0])


@pytest.fixture(scope="module")
def reads(collected: dict[str, Any]) -> Reads:
    found: dict[str, list[Any]] = collected["reads"]
    return {str(node): ((str(play[0]), str(play[1])) if play else None, named) for node, (play, named) in found.items()}


OWN = [f"{ADDED}-sharp", f"{ADDED}-whenever", f"{ADDED}", f"{ADDED}-typical-b", f"{ADDED}-whenever-b", f"{ADDED}-typical-c"]


def test_adding_a_chapter_and_its_checks_changes_only_its_own_files(added: tuple[Path, list[str]], base: Snap, now: Snap,
                                                                    collected: dict[str, Any]):
    _, files = added
    assert sorted(files) == sorted([f"app/ashfall_app/rules/days/{ADDED_DAY}.toml",
                                    "app/ashfall_app/rules/days/order.toml", f"app/{ADDED_MOVES_FILE}",
                                    f"app/{keys.REGISTRY}", keys.BEATS, chapter_checks.TABLE_PATH, f"app/{MODULE_PATH}"])
    assert now.checks == base.checks, "a module the week-two tests import changed"
    assert [c for c in now.checked if base.checked.get(c) != now.checked[c]] == [ADDED]
    before = [s for s in weektwo_shards.SHARDS if s != chapter_checks.EDGE_C]
    assert collected["shards"] == [*before[:-3], *OWN, *before[-3:]], "the old edge's own shard moves to the new edge"


def test_the_shard_check_passes_and_the_new_chapters_tests_are_in_its_shards(collected: dict[str, Any], reads: Reads):
    assert collected["collected"] == 0
    assert [n for n, shard in collected["picked"].items() if shard is None] == [], "a test in no shard"
    assert set(OWN) <= set(collected["picked"].values()), "a shard of the new chapter selects no test"
    assert collected["unresolved"] == [], "a fixture the new chapter's tests read is defined nowhere"
    mine = {node: read for node, read in reads.items() if node.startswith(MODULE_PATH)}
    assert len(mine) == 4, sorted(mine)
    assert all(read[0] is not None and read[0][0] == ADDED for read in mine.values()), mine
    plays_it = {node.split("::")[0] for node, (play, _) in reads.items() if play is not None and play[0] == ADDED}
    assert set(READERS) <= plays_it


PLAN = """import json, sys
from tools.pr_plan import Snap, file_shards, plan
base, now, files, reads = Snap(**json.loads(sys.argv[1])), Snap(**json.loads(sys.argv[2])), json.loads(sys.argv[3]), json.loads(sys.argv[4])
print(json.dumps(plan(base, False, files, now=now, placed=lambda changed: file_shards(changed, reads))))"""
"""The plan tools/pr_plan.py makes in a tree for `files` changed from the base's snapshot to its own (`now`: the tree's keys
are the `now` fixture's, which a plan would otherwise compute again), its shards placed by `reads`."""


@pytest.fixture(scope="module")
def planned(base: Snap, now: Snap, added: tuple[Path, list[str]], collected: dict[str, Any]) -> dict[str, Any]:
    tree, files = added
    run = in_tree(tree, "-c", PLAN, json.dumps(dataclasses.asdict(base)), json.dumps(dataclasses.asdict(now)), json.dumps(files),
                  json.dumps(collected["reads"]))
    assert run.returncode == 0, run.stderr[-2000:]
    found: dict[str, Any] = json.loads(run.stdout.splitlines()[-1])
    return found


def test_the_plan_slices_only_the_added_chapters_shards(planned: dict[str, Any]):
    got = planned
    assert (got["mode"], got["chapters"], got["files"]) == ("slice", [ADDED], [f"app/{MODULE_PATH}"])
    assert got["shards"] == [f"{ADDED}-whenever"]
    assert sorted([*got["shards"], *got["left"]]) == sorted(OWN)


def test_a_base_snapshot_reads_the_checks_table_of_its_own_tree(base_tree: Path, base: Snap):
    assert base.checked == chapter_checks.digests((base_tree / chapter_checks.TABLE_PATH).read_text())
    assert list(base.checked) == list(keys.ORDER[1:])
