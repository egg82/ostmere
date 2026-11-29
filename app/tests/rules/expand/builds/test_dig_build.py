"""A dig, and its step (week-eight-plan item 8), on fixtures/builds/builds.toml merged onto the opening alone: a staged hands
build `only_player = "story"` run by one order card, a line told at two of its stages, a glowing step shown at its last stage
on a morning clock, and a beat at the step's finish. The plants are the fixture edited."""
from pathlib import Path

import pytest

from ashfall_app.engine import HANDS, Rules, Save, Unlock, UnlockKind, advance, new_save, view
from ashfall_app.engine.loop.rates import tapped_cards
from ashfall_app.rules.checks.people.player_checks import unmarked
from ashfall_app.rules.expand.convert import build_rules

from tests.rules.expand.builds.builds_world import HOUR, at, cards, completions, features, opening_of, played, tap, told

DIG, STEP, MORNING = "t_dig", "t_descend", 54 * HOUR
LINES = {"t_l_dig_two": 2, "t_l_dig_four": 4}
TAG = 'id = "t_dig"\nonly_player = "story"\n'
TWIN = '[[triggers]]\nid = "t_open"'


def shown(s: Save, r: Rules) -> bool:
    return Unlock(UnlockKind.CARD, STEP) in view(s, r).unlocked


def test_the_loader_checks_pass_and_the_build_takes_stakes_and_charwood_on_the_hands_with_one_order_card(tmp_path: Path):
    o = opening_of(tmp_path)
    r = build_rules(o)
    dig = next(c for c in r.cards if c.id == DIG)
    assert dig.lane == HANDS and {str(a.store) for a in dig.inputs} == {"t_stakes", "t_charwood"}
    assert [(oc.store, oc.tap_card) for oc in o.order_cards if oc.tap_card == DIG] == [("t_stakes", DIG)]


def test_only_player_story_gives_the_build_no_twin_and_keeps_it_off_a_town_lane(tmp_path: Path):
    o = opening_of(tmp_path)
    dig = next(c for c in o.cards if c.id == DIG)
    assert (dig.lane, dig.only_player, dig.twin_of) == (HANDS, "story", None) and DIG not in {c.id for c in unmarked(o)}
    twin = ('[[cards]]\nid = "t_w_dig"\nlane = "t_w"\ntwin_of = "t_dig"\npresentation = "craft"\nlabel_key = "t_c_dig"\n'
            f'upside_key = "t_up_dig"\nwork_s = 1200\n\n{TWIN}')
    with pytest.raises(ValueError, match="card t_dig: only_player is set, but .* town twin"):
        opening_of(tmp_path, (TWIN, twin))
    with pytest.raises(ValueError, match="card t_dig: only_player is set, but the card is on a townsperson's lane"):
        opening_of(tmp_path, (TAG, f'{TAG}lane = "t_w"\n'))
    assert DIG in {c.id for c in unmarked(opening_of(tmp_path, (TAG, 'id = "t_dig"\n')))}


def test_the_hands_run_the_build_on_its_order_card_and_nothing_else_does(tmp_path: Path):
    o = opening_of(tmp_path)
    r = build_rules(o)
    assert tapped_cards(played(r, o, DIG, 0.25), r) == (DIG,)
    assert completions(played(r, o, DIG, 12), r, DIG) == 5
    assert completions(at(advance(new_save(r), r, 0), r, 12), r, DIG) == 0, "nobody else runs it without the order"


def test_a_line_is_told_at_each_of_two_stages_once_and_the_step_is_shown_at_the_last(tmp_path: Path):
    o = opening_of(tmp_path)
    r = build_rules(o)
    said = [(line.key, line.time) for line in told(r, o, DIG, 12).lines if line.key in LINES]
    assert sorted(k for k, _ in said) == sorted(LINES)
    for key, t in said:
        before, now = played(r, o, DIG, (t - 1) / HOUR), played(r, o, DIG, t / HOUR)
        assert (completions(before, r, DIG), completions(now, r, DIG)) == (LINES[key] - 1, LINES[key]), key
    seen = [(completions(s, r, DIG), shown(s, r)) for s in (played(r, o, DIG, q / 4) for q in range(49))]
    assert {n for n, _ in seen} >= {3, 4, 5}, "every stage up to the last is sampled"
    assert all(on == (n >= 5) for n, on in seen)


def test_the_glowing_step_waits_on_its_morning_and_the_beat_lands_at_its_finish(tmp_path: Path):
    o = opening_of(tmp_path)
    r = build_rules(o)
    built = played(r, o, DIG, 12)
    assert completions(built, r, DIG) == 5 and next(c for c in r.cards if c.id == STEP).glows
    blocker = cards(built, r)[STEP].blocker
    assert blocker is not None and blocker.ready_at == MORNING, "the morning binds, not the hands"
    early = at(built, r, 53)
    assert cards(early, r)[STEP].blocker is not None and "t_b36" not in features(early, r)
    ready = advance(built, r, MORNING)
    assert cards(ready, r)[STEP].blocker is None and "t_b36" not in features(ready, r)
    landed = at(tap(ready, r, STEP), r, 55)
    assert completions(landed, r, STEP) == 1 and "t_b36" in features(landed, r)
