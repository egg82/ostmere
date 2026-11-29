"""A line built from banked stores, and its step (week-eight-plan item 3), on fixtures/builds/builds.toml merged onto the
opening alone: a staged hands build `only_player = "story"` taking two stores whose makers have no cap, run by one order
card; a glowing step shown at its last stage whose sole require is a morning on a clock; a beat at the step's finish once
an arrivals count and a feature hold. The plants are the fixture edited."""
from pathlib import Path

import pytest

from ashfall_app.engine import HANDS, advance, new_save
from ashfall_app.engine.loop.rates import tapped_cards
from ashfall_app.rules.checks.people.player_checks import unmarked
from ashfall_app.rules.expand.convert import build_rules

from tests.rules.expand.builds.builds_world import HOUR, at, cards, completions, features, makers, opening_of, played, tap

LINE, STEP, MORNING = "t_line", "t_walk", 30 * HOUR
STORES = ("t_cord", "t_stakes")
MAKER = 'outcome = { stores = [{ store = "t_cord", items = 1 }] }'
COUNT = 'outcome = { stores = [{ store = "t_arrivals", items = 6 }] }'
V1 = '  { unlock_kind = "feature", id = "t_v1" },\n'
TAG = 'id = "t_line"\nonly_player = "story"\n'
TWIN = '[[triggers]]\nid = "t_open"'


def test_every_stage_store_has_a_maker_with_no_cap_and_the_loader_checks_pass(tmp_path: Path):
    r = build_rules(opening_of(tmp_path))
    line = next(c for c in r.cards if c.id == LINE)
    assert {str(a.store) for a in line.inputs} == set(STORES)
    for store in STORES:
        assert makers(r, store), store


def test_a_capped_maker_is_not_one_and_the_finite_check_refuses_the_build_once_the_bank_is_short(tmp_path: Path):
    capped = (MAKER, f"cap = 1\n{MAKER}")
    assert makers(build_rules(opening_of(tmp_path, capped)), "t_cord") == []
    with pytest.raises(ValueError, match="store t_cord"):
        opening_of(tmp_path, capped, ("initial_items = 9", "initial_items = 4"))


def test_the_banked_stores_finish_the_build_on_its_order_card_and_the_step_lands_at_the_clock(tmp_path: Path):
    o = opening_of(tmp_path)
    r = build_rules(o)
    built = played(r, o, LINE, 6)
    assert completions(built, r, LINE) == 3 and next(c for c in r.cards if c.id == STEP).glows
    blocker = cards(built, r)[STEP].blocker
    assert blocker is not None and blocker.ready_at == MORNING, "the morning binds, not the hands"
    early = at(built, r, 29)
    assert cards(early, r)[STEP].blocker is not None and "t_b34" not in features(early, r)
    ready = advance(built, r, MORNING)
    assert cards(ready, r)[STEP].blocker is None and completions(ready, r, STEP) == 0
    landed = at(tap(ready, r, STEP), r, 31)
    assert completions(landed, r, STEP) == 1 and "t_b34" in features(landed, r)


def test_the_beat_waits_while_the_feature_is_never_told(tmp_path: Path):
    o = opening_of(tmp_path, (V1, ""))
    r = build_rules(o)
    s = at(tap(advance(played(r, o, LINE, 6), r, MORNING), r, STEP), r, 40)
    assert completions(s, r, STEP) == 1 and "t_b34" not in features(s, r)


def test_the_beat_waits_with_the_count_one_short_and_lands_when_it_is_met(tmp_path: Path):
    """The finite check refuses a count nothing more can supply, so the short count is the last arrival not yet come."""
    last = f'[[triggers]]\nid = "t_arrived_last"\nwhen = {{ test = "after_time", value = {40 * HOUR} }}\n{COUNT.replace("6", "1")}\n\n'
    o = opening_of(tmp_path, (COUNT, COUNT.replace("6", "5")), (TWIN, f"{last}{TWIN}"))
    r = build_rules(o)
    s = at(tap(advance(played(r, o, LINE, 6), r, MORNING), r, STEP), r, 35)
    assert completions(s, r, STEP) == 1 and "t_b34" not in features(s, r)
    assert "t_b34" in features(at(s, r, 41), r)


def test_the_build_is_on_the_hands_with_a_reason_and_no_twin_and_a_twin_or_a_town_lane_fails_the_loader(tmp_path: Path):
    o = opening_of(tmp_path)
    line = next(c for c in o.cards if c.id == LINE)
    assert (line.lane, line.only_player, line.twin_of) == (HANDS, "story", None)
    assert LINE not in {c.id for c in unmarked(o)}
    twin = ('[[cards]]\nid = "t_w_line"\nlane = "t_w"\ntwin_of = "t_line"\npresentation = "craft"\nlabel_key = "t_c_line"\n'
            f'upside_key = "t_up_line"\nwork_s = 1800\n\n{TWIN}')
    with pytest.raises(ValueError, match="card t_line: only_player is set, but .* town twin"):
        opening_of(tmp_path, (TWIN, twin))
    with pytest.raises(ValueError, match="card t_line: only_player is set, but the card is on a townsperson's lane"):
        opening_of(tmp_path, (TAG, f'{TAG}lane = "t_w"\n'))


def test_a_build_with_no_reason_is_listed_among_the_player_cards_nothing_else_covers(tmp_path: Path):
    assert LINE in {c.id for c in unmarked(opening_of(tmp_path, (TAG, 'id = "t_line"\n')))}


def test_the_order_card_taps_the_build_on_the_hands_and_nothing_else_runs_it(tmp_path: Path):
    o = opening_of(tmp_path)
    r = build_rules(o)
    assert [oc.store for oc in o.order_cards if oc.tap_card == LINE] == ["t_cord"]
    assert tapped_cards(played(r, o, LINE, 0.25), r) == (LINE,)
    assert completions(at(advance(new_save(r), r, 0), r, 6), r, LINE) == 0
