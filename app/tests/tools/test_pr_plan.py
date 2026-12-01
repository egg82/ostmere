"""A pull request's plan (tools/pr_plan.py) follows which chapters' own inputs changed, and falls to the smoke wherever no
chapter's saved end before it could be the base's."""
from dataclasses import replace
from pathlib import Path

import yaml

import pytest

from tests.weektwo import keys
from tests.weektwo.checks.chapter_checks import EDGE, EDGE_C
from tools import weektwo_shards
from tools.pr_plan import Placed, Snap, file_shards, here, plan
from tools.weektwo_shards import NIGHTLY_ONLY, SHARDS, WHOLE_GAME, shards_of_chapter

BASE = here()


@pytest.fixture(scope="module")
def placed() -> Placed:
    """file_shards over one collection of this checkout."""
    reads = weektwo_shards.placed()
    return lambda files: file_shards(files, reads)


def changed(**edits: str) -> Snap:
    return replace(BASE, own={**BASE.own, **edits})


def test_nothing_changed_plays_nothing_of_week_two():
    assert plan(BASE, False, [])["mode"] == "none"


def test_a_touched_chapter_is_sliced_and_one_before_it_is_not_touched():
    got = plan(changed(twelve="x", nineteen="y"), False, [])
    assert (got["mode"], got["chapters"]) == ("slice", ["twelve", "nineteen"])
    assert got["base_keys"] == BASE.key
    assert got["shards"] == ["twelve-typical", "twelve", "nineteen"] and got["left"] == []


def test_a_chapter_with_two_routes_plays_one_job_per_shard_and_a_long_shard_is_left_to_the_nightly():
    got = plan(changed(twentyfive="x"), False, [])
    assert (got["shards"], got["left"]) == (["twentyfive-whenever"], ["twentyfive-sharp", "twentyfive"])
    assert NIGHTLY_ONLY >= {"twentyfive-sharp", "twentyfive"}
    got = plan(changed(twentyseven="x"), False, [])
    assert (got["shards"], got["left"]) == (["twentyseven-whenever"], ["twentyseven-sharp", "twentyseven"])
    got = plan(changed(twentynine="x"), False, [])
    assert (got["shards"], got["left"]) == (["twentynine-whenever"], ["twentynine-sharp", "twentynine"])
    got = plan(changed(thirty="x"), False, [])
    assert (got["shards"], got["left"]) == (["thirty-whenever"], ["thirty-sharp", "thirty"])
    got = plan(changed(thirtyone="x"), False, [])
    assert (got["shards"], got["left"]) == (["thirtyone-whenever"], ["thirtyone-sharp", "thirtyone"])
    got = plan(changed(thirtythree="x"), False, [])
    assert (got["shards"], got["left"]) == (["thirtythree-whenever"], ["thirtythree-sharp", "thirtythree", "thirtythree-typical-b", "thirtythree-whenever-b"])
    assert plan(changed(eighteen="x"), False, [])["shards"] == ["eighteen"]
    assert plan(changed(fifteen="x"), False, [])["shards"] == ["fifteen"]


def test_a_changed_week_two_test_file_plays_the_shards_its_tests_are_in_with_no_chapter_touched(placed: Placed):
    twelve = "app/tests/weektwo/chapters/test_weektwo_twelve.py"
    got = plan(BASE, False, [twelve, "app/tests/weektwo/ends.py", "docs/x.md"], placed=placed)
    assert (got["mode"], got["chapters"], got["files"]) == ("slice", [], [twelve])
    assert got["shards"] == ["twelve-typical", "twelve"] and got["left"] == []
    both = plan(BASE, False, [twelve, "app/tests/weektwo/checks/test_weektwo_goals.py"], placed=placed)
    edge = [n for n in shards_of_chapter(EDGE) if n != EDGE_C]
    assert both["shards"] == ["twelve-typical", "twelve", *(n for n in edge if n not in NIGHTLY_ONLY)]
    assert both["left"] == [n for n in edge if n in NIGHTLY_ONLY] and both["left"], "the goals walk is the edge chapter's"


def test_a_changed_conftest_plays_every_shard_and_a_test_file_with_no_play_none(placed: Placed):
    got = plan(BASE, False, ["app/tests/weektwo/conftest.py"], placed=placed)
    assert got["shards"] == [n for n in SHARDS if n not in NIGHTLY_ONLY]
    got = plan(BASE, False, ["app/tests/weektwo/saves/test_chapter_added.py"], placed=placed)
    assert (got["mode"], got["shards"], got["left"]) == ("slice", [], [])


def test_a_chapters_changed_row_of_the_checks_table_slices_that_chapter_alone():
    got = plan(replace(BASE, checked={**BASE.checked, "twelve": "x"}), False, [])
    assert (got["mode"], got["chapters"], got["shards"]) == ("slice", ["twelve"], ["twelve-typical", "twelve"])
    older = plan(replace(BASE, checked={}), False, [])
    assert older["chapters"] == list(keys.ORDER[1:]), "a base older than the table reruns every chapter's checks"


def test_week_one_a_changed_shared_input_and_a_base_without_keys_are_the_smoke():
    assert plan(changed(week1="x"), False, [])["mode"] == "smoke"
    assert plan(replace(BASE, shared="another"), False, [])["mode"] == "smoke"
    assert plan(None, False, [])["mode"] == "smoke"


def test_a_change_every_chapter_reads_also_plays_the_whole_game_shards_from_the_start():
    for got in (plan(replace(BASE, shared="another"), False, []), plan(changed(week1="x"), False, [])):
        assert got["mode"] == "smoke" and got["shards"] == ["smoke"] and got["left"] == []
        assert got["whole_game"] == sorted(WHOLE_GAME)
    for got in (plan(None, False, []), plan(changed(fifteen="x"), False, [], lambda key: False), plan(changed(twelve="x"), False, [])):
        assert got["whole_game"] == []
    assert plan(None, False, [])["shards"] == ["smoke"]
    assert plan(changed(fifteen="x"), False, [], lambda key: False)["shards"] == ["smoke"]
    assert "makers-typical" in WHOLE_GAME and WHOLE_GAME <= set(SHARDS) - NIGHTLY_ONLY


def test_the_whole_game_job_has_one_leg_per_whole_game_shard():
    ci = yaml.safe_load((Path(__file__).resolve().parents[3] / ".github" / "workflows" / "ci.yml").read_text())
    assert ci["jobs"]["playthrough-whole-game"]["strategy"]["matrix"]["shard"] == sorted(WHOLE_GAME)


def test_the_label_asks_for_everything():
    assert plan(changed(twelve="x"), True, [])["mode"] == "full"


def test_a_slice_whose_chapter_before_has_no_saved_end_in_the_last_nightly_plays_the_smoke():
    got = plan(changed(fifteen="x"), False, [], lambda key: False)
    assert (got["mode"], got["shards"], got["why"]) == (
        "smoke", ["smoke"], "the last nightly holds no saved end of the chapter before fifteen")
    held = {BASE.key["twelve"], BASE.key["eleven"]}
    assert plan(changed(fifteen="x", twelve="y"), False, [], lambda key: key in held)["mode"] == "slice"
    assert plan(changed(eighteen="x"), False, [], lambda key: False)["mode"] == "smoke"


def test_a_change_only_the_checks_read_plays_every_chapters_tests_on_its_saved_end():
    got = plan(replace(BASE, checks="another"), False, [])
    assert (got["mode"], got["chapters"], got["base_keys"]) == ("slice", list(keys.ORDER[1:]), BASE.key)
    assert got["shards"] == [n for n in SHARDS if n not in NIGHTLY_ONLY]
    assert plan(replace(BASE, checks=""), False, [])["mode"] == "slice", "a base older than the checks digest"
    assert plan(replace(changed(twelve="x"), checks="another"), False, [])["chapters"] == list(keys.ORDER[1:])
