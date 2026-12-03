"""A chapter added at the end leaves every earlier chapter's key alone, so its pull request plays only it, from the saved
end of the chapter before (keys.py). The end-to-end tests copy the tree, add a chapter the way a content pull request
does (its toml and moves, a row in tests/weektwo/chapters.toml and in the loader's days/order.toml, a block and a side
layer entry in beats.yaml, an edited gate past the edge) and compute the keys there as tools/pr_plan.py computes a base's.
A saved end played before the chapter existed loads under the rules with it, widened (widen.py), equal to the same play
under those rules wherever the new content has not acted."""
import dataclasses
import hashlib
import shutil
import tomllib
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest

from ashfall_app.engine import Rules
from ashfall_app.rules.chapter_files import day
from ashfall_app.rules.schema import CLOSING, DAYS, OPENING, Opening, load_opening, to_rules
from tests.daythree.play.content import rules3
from tests.rules.play.playthrough import Player
from tests.weektwo import ends, keys
from tests.weektwo.keying.beats import block_starts
from tests.weektwo.keying.shape import masked, rules_through, shapes_of
from tests.weektwo.widen import WidenError
from tools.pr_plan import Snap, plan, snapshot

REPO = keys.APP.parent
COPIED = ("app/ashfall_app", "app/tests", "app/tools", "app/client/src/game", "content/beats.yaml")
SKIPPED = shutil.ignore_patterns("__pycache__", "captured", "build", "node_modules")
ADDED = "zz"
ADDED_DAY = "week_zz/day_zz"
ADDED_MOVES_FILE = "tests/weektwo/weekzz.py"
LAST = keys.ROWS[-1]
"""The last chapter today, which ADDED follows."""
ADDED_TOML = """version = 1
end_feature = "zz_end"

[[stores]]
id = "zz_clock"
label_key = "store_zz_clock"
cap_items = 1
hidden = true

[[triggers]]
id = "t_zz"
when = { test = "after_time", value = 900000000 }
[triggers.outcome]
stores = [{ store = "zz_clock", items = 1 }]
unlocks = [{ unlock_kind = "feature", id = "zz_end" }]

[[features]]
id = "zz_end"

[text]
store_zz_clock = "x"
"""
"""A chapter far past every play: a hidden store, a trigger and its end feature, all new ids, placed before the closing
chapters, so the trigger and store lists of the shipped rules gain an entry in the middle."""
ADDED_MOVES = (f"from {str(LAST['moves']).removesuffix('.py').replace('/', '.')} import {LAST['play']}\n\n\n"
               f"def day_zz(name: str):\n    return {LAST['play']}(name)\n")


def rewrite(path: Path, old: str, new: str) -> None:
    text = path.read_text()
    assert text.count(old) == 1, f"{path.name}: {old!r}"
    path.write_text(text.replace(old, new, 1))


def copy_tree(dst: Path) -> Path:
    for entry in COPIED:
        src, to = REPO / entry, dst / entry
        to.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(src, to, ignore=SKIPPED) if src.is_dir() else shutil.copy(src, to)
    return dst


def add_chapter(tree: Path) -> list[str]:
    """`tree` with ADDED at the end; the files a pull request adding it changes."""
    app = tree / "app"
    days = app / "ashfall_app/rules/days"
    (days / ADDED_DAY).parent.mkdir()
    (days / f"{ADDED_DAY}.toml").write_text(ADDED_TOML)
    last_day = LAST["days"][-1]
    rewrite(days / "order.toml", f'"{last_day}",\n]', f'"{last_day}",\n  "{ADDED_DAY}",\n]')
    (app / ADDED_MOVES_FILE).write_text(ADDED_MOVES)
    with (app / keys.REGISTRY).open("a") as f:
        f.write(f'\n[[chapter]]\nname = "{ADDED}"\ndays = ["{ADDED_DAY}"]\nbeats = ["day_zz"]\n'
                f'moves = "{ADDED_MOVES_FILE}"\nplay = "day_zz"\npush = ["typical", "sharp", "whenever"]\n')
    beats = tree / keys.BEATS
    rewrite(beats, "\n# The side layer:", "\nday_zz:\n  - {id: ZZ1, kind: beat, region: R1, target_day: 47, visit: 47a}\n"
            "\n# The side layer:")
    rewrite(beats, "gate: {hours_after: {beat: B30, hours: 20}}}\n",
            "gate: {hours_after: {beat: B30, hours: 20}}}\n  - {id: SL99, kind: find, chapter: day_zz, thread: th-town}\n")
    rewrite(beats, "{id: B38, region: R4, target_day: 57, weekly: false, gate: {all: [{region_days: {region: R4, days: 1}}, {beat: B37}]},",
            "{id: B38, region: R4, target_day: 57, weekly: false, gate: {all: [{region_days: {region: R4, days: 1}}, {beat: ZZ1}]},")
    return [f"app/ashfall_app/rules/days/{ADDED_DAY}.toml", "app/ashfall_app/rules/days/order.toml",
            f"app/{ADDED_MOVES_FILE}", f"app/{keys.REGISTRY}", keys.BEATS]


SNAPS: dict[str, Snap] = {}
"""Each snapshot made, by the digest of the files it was made from: a tree's keys are a function of its files alone, so a
tree another module copied the same way is not computed twice."""


def tree_digest(tree: Path) -> str:
    h = hashlib.sha256()
    for f in sorted(tree.rglob("*")):
        if f.is_file():
            h.update(f.relative_to(tree).as_posix().encode() + b"\0" + f.read_bytes())
    return h.hexdigest()


def snap(tree: Path) -> Snap:
    """`tree`'s keys, computed as tools/pr_plan.py computes a base's: in a process of their own, which takes seconds."""
    digest = tree_digest(tree)
    if digest not in SNAPS:
        found = snapshot(tree)
        assert found is not None, "the copied tree computes no keys"
        SNAPS[digest] = found
    return SNAPS[digest]


def concurrently(*work: Callable[[], Any]) -> list[Any]:
    """What each of `work` returns, run together: the keys of a tree and a collection in another are processes that wait on
    nothing but the machine."""
    with ThreadPoolExecutor(len(work)) as pool:
        return [f.result() for f in [pool.submit(w) for w in work]]


@pytest.fixture(scope="module")
def base_tree(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return copy_tree(tmp_path_factory.mktemp("base"))


@pytest.fixture(scope="module")
def trees(tmp_path_factory: pytest.TempPathFactory, base_tree: Path) -> tuple[Path, list[str], Path]:
    """The tree with ADDED and the files that adds, and one with ADDED and a number in day forty-three's file changed."""
    added_tree = tmp_path_factory.mktemp("added")
    shutil.copytree(base_tree, added_tree, dirs_exist_ok=True)
    files = add_chapter(added_tree)
    edited = tmp_path_factory.mktemp("edited")
    shutil.copytree(base_tree, edited, dirs_exist_ok=True)
    add_chapter(edited)
    rewrite(edited / "app/ashfall_app/rules/days/week_seven/day_forty_three.toml",
            'when = { test = "after_time", value = 3628800 }', 'when = { test = "after_time", value = 3628801 }')
    return added_tree, files, edited


@pytest.fixture(scope="module")
def snaps(base_tree: Path, trees: tuple[Path, list[str], Path]) -> tuple[Snap, Snap, Snap]:
    """The keys of the base, of the tree with ADDED and of the one with it edited, computed together."""
    added_tree, _, edited = trees
    base_snap, added_snap, edited_snap = concurrently(lambda: snap(base_tree), lambda: snap(added_tree), lambda: snap(edited))
    return base_snap, added_snap, edited_snap


@pytest.fixture(scope="module")
def base(snaps: tuple[Snap, Snap, Snap]) -> Snap:
    return snaps[0]


@pytest.fixture(scope="module")
def added(snaps: tuple[Snap, Snap, Snap], trees: tuple[Path, list[str], Path]) -> tuple[Snap, list[str]]:
    return snaps[1], trees[1]


@pytest.fixture(scope="module")
def added_and_edited(snaps: tuple[Snap, Snap, Snap]) -> Snap:
    """ADDED, and a number in day forty-three's file changed."""
    return snaps[2]


def moved(before: Snap, after: Snap) -> list[str]:
    return [c for c in after.key if before.key.get(c) != after.key[c]]


def test_a_chapter_added_at_the_end_leaves_every_earlier_key_alone(base: Snap, added: tuple[Snap, list[str]]):
    now, _ = added
    assert list(base.key) == list(keys.ORDER) and list(now.key) == [*keys.ORDER, ADDED]
    assert now.shared == base.shared
    assert moved(base, now) == [ADDED]


def test_editing_a_chapter_re_keys_it_and_every_one_after(base: Snap, added_and_edited: Snap):
    assert moved(base, added_and_edited) == [*keys.ORDER[keys.ORDER.index("fortythree"):], ADDED]


def test_the_plan_plays_only_the_added_chapter(base: Snap, added: tuple[Snap, list[str]], added_and_edited: Snap):
    now, files = added
    got = plan(base, False, files, now=now)
    assert (got["mode"], got["chapters"], got["files"]) == ("slice", [ADDED], [])
    assert plan(base, False, files, now=added_and_edited)["chapters"] == ["fortythree", ADDED]


@pytest.fixture(scope="module")
def built() -> list[Rules]:
    """The rules through week one and through day forty-three, closing included (unchecked: the prestige nodes name
    stores of later days)."""
    every = rules_through(Opening.model_validate(tomllib.loads(OPENING.read_text())), DAYS)
    return [every[DAYS.index(day(name))] for name in ("week_one/day_six", "week_seven/day_forty_three")]


def with_requires_grown(rules: Rules, trigger: str) -> Rules:
    """`rules` with `trigger` given one more requirement: its structure changed, as a later chapter's merge can."""
    return dataclasses.replace(rules, triggers=tuple(
        dataclasses.replace(t, requires=(*t.requires, t.when)) if t.id == trigger else t for t in rules.triggers))


def test_a_later_chapters_change_to_an_earlier_entity_re_keys_from_the_chapter_it_is_through(built: list[Rules]):
    week1, fortythree = built
    through = {"week1": week1, "fortythree": fortythree}
    today = shapes_of(rules3(), through)
    late = shapes_of(with_requires_grown(rules3(), "t_w1"), through)
    early = shapes_of(with_requires_grown(rules3(), "t_night"), through)
    assert [c for c in through if today[c] != late[c]] == ["fortythree"]
    assert [c for c in through if today[c] != early[c]] == ["week1", "fortythree"]


def test_shape_ignores_a_changed_number_and_sees_an_added_id():
    rules = rules3()
    first = rules.stores[0]
    kept = dataclasses.replace(rules, stores=(dataclasses.replace(first, cap=first.cap + 1), *rules.stores[1:]))
    added = dataclasses.replace(rules, stores=(*rules.stores, dataclasses.replace(first, id="zz_probe")))
    assert masked(rules) == masked(kept)
    assert masked(rules) != masked(added)
    assert rules.stores[0] != kept.stores[0], "the control changed something"


PLAYED_S = 40 * 60


@pytest.fixture(scope="module")
def plays() -> tuple[Rules, Player, Player]:
    """The opening's player under the rules without the last day and under today's, the same span."""
    old = to_rules(load_opening(OPENING, (*DAYS[:-1], *CLOSING)))
    before, now = Player(old), Player(rules3())
    before.play(PLAYED_S)
    now.play(PLAYED_S)
    return old, before, now


def test_a_play_saved_before_a_chapter_existed_loads_widened_as_the_same_play_under_it(plays: tuple[Rules, Player, Player]):
    old, before, now = plays
    assert ends.differs(before, now), "the control: unwidened, the plays differ in shape"
    loaded = ends.load_of(ends.dump_of(before, old), (), rules3())
    assert ends.differs(loaded, now) == []
    assert ends.differs(ends.load_of(ends.dump_of(now, rules3()), (), rules3()), now) == []


def test_a_saved_end_never_loads_under_rules_that_drop_its_ids(plays: tuple[Rules, Player, Player]):
    old, _, now = plays
    with pytest.raises(WidenError, match="key should have moved"):
        ends.load_of(ends.dump_of(now, rules3()), (), old)


def test_the_registry_is_the_loaders_order_and_names_beats_blocks_that_exist():
    order = tomllib.loads((keys.APP / keys.LOADER_ORDER).read_text())["days"]
    assert order == [d for r in keys.ROWS for d in r["days"]]
    blocks = {name for _, name in block_starts((REPO / keys.BEATS).read_text())}
    assert keys.owned_blocks() and keys.owned_blocks() <= blocks
