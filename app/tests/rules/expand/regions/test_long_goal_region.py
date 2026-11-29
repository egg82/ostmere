"""The long goal and a region opened (week-eight-plan item 12), on fixtures/region/longgoal.toml merged onto the opening
alone: a staged hands build on one order card, taking a store a hands card keeps and two banked stores with makers that have
no cap; a glowing step held to a morning on a clock; the beat at the step's finish, which starts the next region's clock,
places a stamp and unlocks the feature a fixed lane's card requires at most zero of. Each plant is the fixture edited."""
from pathlib import Path

import pytest

from ashfall_app.api.service import Game
from ashfall_app.engine import Rules, Save, advance
from ashfall_app.rules.schema import OPENING, load_opening
from ashfall_app.saves.ruleset import ruleset

from tests.rules.expand.regions.world import (
    FIXTURE, GOAL, HOUR, MORNING, STEP, amount, at, built, cards, completions, features, opening_of, tap, world,
)

STORES = ("t_out", "t_cord", "t_stakes")
def landed(tmp_path: Path) -> tuple[Rules, Save]:
    """The goal built on its order card, the step tapped at the morning and landed an hour on."""
    o, r = world(tmp_path)
    return r, at(tap(advance(built(r, o, 6), r, MORNING), r, STEP), r, 31)


def test_the_stages_take_three_stores_and_each_has_a_maker_with_no_cap_and_the_loader_checks_pass(tmp_path: Path):
    _, r = world(tmp_path)
    goal = next(c for c in r.cards if c.id == GOAL)
    assert {str(a.store) for a in goal.inputs} == set(STORES)
    for store in STORES:
        assert [c.id for c in r.cards if c.cap is None and any(str(a.store) == store for a in c.outcome.stores)], store


def test_a_capped_maker_is_not_one_and_the_finite_check_refuses_a_bank_that_runs_short(tmp_path: Path):
    maker = 'outcome = { stores = [{ store = "t_cord", items = 1 }] }'
    opening_of(tmp_path, (maker, f"cap = 1\n{maker}"))
    with pytest.raises(ValueError, match="store t_cord"):
        opening_of(tmp_path, (maker, f"cap = 1\n{maker}"), ("initial_items = 9", "initial_items = 4"))


def test_the_order_card_builds_every_stage_and_the_step_shows_at_the_last(tmp_path: Path):
    o, r = world(tmp_path)
    two = built(r, o, 2)
    assert completions(two, r, GOAL) == 2 and STEP not in cards(two, r)
    done = built(r, o, 6)
    assert completions(done, r, GOAL) == 3 and next(c for c in r.cards if c.id == STEP).glows
    assert STEP in cards(done, r)
    assert [amount(done, r, s) for s in STORES] == [0, 0, 10]


def test_the_step_lands_at_the_morning_and_not_before(tmp_path: Path):
    o, r = world(tmp_path)
    done = built(r, o, 6)
    blocker = cards(done, r)[STEP].blocker
    assert blocker is not None and blocker.ready_at == MORNING, "the morning binds, not the hands"
    assert cards(at(done, r, 29.9), r)[STEP].blocker is not None
    ready = advance(done, r, MORNING)
    assert cards(ready, r)[STEP].blocker is None
    tapped = tap(ready, r, STEP)
    lands = cards(tapped, r)[STEP].completes_at
    assert lands is not None and lands > MORNING
    assert "t_crossed" not in features(advance(tapped, r, lands - 1), r), "a tap takes its bar"
    assert "t_crossed" in features(advance(tapped, r, lands), r)


def test_the_countdown_runs_from_the_beat_that_unlocks_its_clock(tmp_path: Path):
    late = (f'id = "t_clock_on"\nwhen = {{ test = "after_time", value = 0 }}',
            f'id = "t_clock_on"\nwhen = {{ test = "after_time", value = {5 * HOUR} }}')
    o, r = world(tmp_path, late)
    blocker = cards(built(r, o, 6), r)[STEP].blocker
    assert blocker is not None and blocker.ready_at == MORNING + 5 * HOUR


def test_the_regions_clock_is_still_before_the_beat_and_runs_an_hour_an_hour_from_it(tmp_path: Path):
    o, r = world(tmp_path)
    ready = advance(built(r, o, 6), r, MORNING)
    assert amount(ready, r, "t_far_clock") == 0
    tapped = tap(ready, r, STEP)
    lands = cards(tapped, r)[STEP].completes_at
    assert lands is not None
    beat = advance(tapped, r, lands)
    assert amount(beat, r, "t_far_clock") == 0, "the clock starts at the beat"
    assert amount(advance(beat, r, lands + 10 * HOUR), r, "t_far_clock") == pytest.approx(10)
    assert "t_far_late" not in features(advance(beat, r, lands + 7 * HOUR), r), "a beat on the clock waits for its hours"
    assert "t_far_late" in features(advance(beat, r, lands + 8 * HOUR), r)


def test_the_stamp_is_placed_at_the_finish_and_not_before(tmp_path: Path):
    o, r = world(tmp_path)
    content = Game(load_opening(OPENING, (FIXTURE,)), ruleset(load_opening(OPENING, (FIXTURE,)), "test", 1)).content()
    [place] = [p for p in content.places if p.place == "t_p_edge"]
    assert (place.stamp.value, place.reveal.id) == ("crossing", "t_crossed")
    ready = advance(built(r, o, 6), r, MORNING)
    assert "t_crossed" not in features(ready, r)
    assert "t_crossed" in features(at(tap(ready, r, STEP), r, 31), r)


def test_the_fixed_lanes_card_goes_with_the_feature_and_the_other_lanes_stays(tmp_path: Path):
    o, r = world(tmp_path)
    before = cards(built(r, o, 6), r)
    assert before["t_fixed_far"].blocker is None and before["t_other_far"].blocker is None
    r, after = landed(tmp_path)
    c = cards(after, r)
    assert "t_stays" in features(after, r)
    assert c["t_fixed_far"].blocker is not None and c["t_other_far"].blocker is None


def test_a_card_without_the_require_stays_open_on_the_fixed_lane(tmp_path: Path):
    bare = ('requires = [{ test = "at_most", subject_kind = "unlocked", unlock_kind = "feature", id = "t_stays", value = 0 }]\n', "")
    o, r = world(tmp_path, bare)
    s = at(tap(advance(built(r, o, 6), r, MORNING), r, STEP), r, 31)
    assert "t_stays" in features(s, r) and cards(s, r)["t_fixed_far"].blocker is None
