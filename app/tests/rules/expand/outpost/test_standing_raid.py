"""A standing raid (week-eight-plan item 6), on fixtures/outpost/outpost.toml merged onto the opening alone: a side and a threat,
a standing fight once an hour (the engine's least rate) from the outpost's third stage whose loss takes one of the outpost's
store, nothing when it is empty, a step on the threat from a trigger on a clock and never on the side, and a journal page
whose runner is the raid. Odds are read off the fight view and the flows off the stores between two instants. The plants are the
fixture edited."""
from pathlib import Path

import pytest

from ashfall_app.engine import BP, QUANTITY_SCALE as Q, RATE_SCALE, Rules, Save, UnlockKind, advance, view
from ashfall_app.rules.expand.convert import build_rules

from tests.rules.expand.outpost.outpost_world import HOUR, opening_of, played, rules_of, stored

TWO = ("o_b_o_watch", "o_c_o_watch")
STEPLESS = (6, 9)
"""Hours the raid has run and the step has not landed: the third stage is at about four and a half, the step six hours on."""
STEPPED = (13, 15)
NO_GRANT = 'stores = [{ store = "o_seam", items = 12 }], '
DUSK_WHEN = 'id = "o_dusk", value = 6 }'


def odds(s: Save, r: Rules) -> int:
    (f,) = view(s, r).fights
    return f.loss_bp


def span(tmp_path: Path, hours: tuple[int, int], *watch: str,
         edits: tuple[tuple[str, str], ...] = ()) -> tuple[tuple[float, float, float], Save, Rules]:
    """The per-hour rates the raid ran at between two hours of play: seam taken, raids lost, raids fought."""
    o = opening_of(tmp_path, *edits)
    r = build_rules(o)
    a = played(r, o, hours[0], *watch)
    b = advance(a, r, hours[1] * HOUR)
    n = hours[1] - hours[0]
    take, lost, fought = ((stored(a, r, st) - stored(b, r, st)) * sign / (n * Q) for st, sign in (("o_seam", 1), ("o_lost", -1), ("o_fought", -1)))
    return (take, lost, fought), a, r


def test_the_odds_are_the_base_unwatched_and_fall_with_each_listed_hold(tmp_path: Path):
    o = opening_of(tmp_path)
    r = build_rules(o)
    shares = {}
    for watch in ((), TWO[:1], TWO):
        s = played(r, o, STEPLESS[0], *watch)
        (f,) = view(s, r).fights
        held = sum(m.amount_bp for m in f.power.adds)
        assert held == len(watch) * BP, "the holds the strength lists are the lanes on watch"
        assert f.power.value == 10 * (1 + len(watch)) and f.threat_strength.value == 10
        shares[len(watch)] = f.loss_bp
    assert shares == {0: 5000, 1: 3334, 2: 2500}


def test_a_fixture_with_two_watch_lanes_loses_at_their_odds_and_with_none_at_the_base(tmp_path: Path):
    (none_take, none_lost, fought), _, _ = span(tmp_path, STEPLESS)
    (two_take, two_lost, two_fought), _, _ = span(tmp_path, STEPLESS, *TWO)
    assert none_lost == pytest.approx(0.5, abs=0.01) and two_lost == pytest.approx(0.25, abs=0.01)
    assert none_take == pytest.approx(none_lost, abs=0.01) and two_take == pytest.approx(two_lost, abs=0.01)
    assert fought == pytest.approx(1, abs=0.01) and two_fought == pytest.approx(1, abs=0.01), "one fight an hour either way"


def test_preparing_loses_measurably_fewer_raids_than_not(tmp_path: Path):
    (_, none_lost, _), _, _ = span(tmp_path, STEPLESS)
    (_, two_lost, _), _, _ = span(tmp_path, STEPLESS, *TWO)
    assert two_lost * 4 <= none_lost * 3


def test_the_raid_fights_once_an_hour_the_engines_least_rate_and_takes_at_most_the_designed_share(tmp_path: Path):
    r = rules_of(tmp_path)
    (raid,) = [a.fight for a in r.standing if a.fight is not None]
    assert raid.per_hour == RATE_SCALE, "one whole fight an hour"
    (take, lost, fought), a, r2 = span(tmp_path, STEPPED)
    assert fought == pytest.approx(1, abs=0.01)
    assert take == pytest.approx(lost, abs=0.01) and 0.5 < take <= 0.56, "the worst the raid takes, unwatched after its step"
    assert stored(a, r2, "o_seam") > 0


def test_a_loss_with_the_store_empty_takes_nothing(tmp_path: Path):
    (take, lost, fought), a, r = span(tmp_path, (6, 12), edits=((NO_GRANT, ""),))
    assert (take, lost, fought) == (0, 0, 0), "the raid with nothing to take pauses, and its tallies with it"
    assert stored(advance(a, r, 30 * HOUR), r, "o_seam") == 0


def test_the_step_lifts_the_threat_alone_at_its_clock_and_leaves_the_side_as_the_watch_made_it(tmp_path: Path):
    o = opening_of(tmp_path)
    r = build_rules(o)
    before, after = (played(r, o, h, *TWO) for h in (STEPLESS[1], STEPPED[0]))
    (b,), (a,) = view(before, r).fights, view(after, r).fights
    assert (b.threat_strength.value, a.threat_strength.value) == (10, 12), "twenty-five percent, rounded down once"
    assert b.power.value == a.power.value == 30, "the side is the lanes on watch and nothing else"
    assert odds(after, r) > odds(before, r)


def plant(tmp_path: Path, *edits: tuple[str, str]) -> str:
    with pytest.raises(ValueError) as e:
        opening_of(tmp_path, *edits)
    return str(e.value)


PLANTS = {
    "the step reads the outpost's own store": (DUSK_WHEN, 'id = "o_seam", value = 6 }'),
    "the step reads an unlock": (
        'when = { test = "at_least", subject_kind = "store", id = "o_dusk", value = 6 }',
        'when = { test = "at_least", subject_kind = "unlocked", unlock_kind = "feature", id = "o_camp_half", value = 1 }'),
}


@pytest.mark.parametrize("name", PLANTS)
def test_a_step_that_reads_anything_but_a_clock_is_refused_naming_it(tmp_path: Path, name: str):
    assert "o_raid_step" in plant(tmp_path, PLANTS[name])


def test_a_clock_the_watch_card_feeds_is_refused_naming_the_step(tmp_path: Path):
    """Threats ramp by time, never by defences: a clock a watch card makes is the watch's, not time's."""
    fed = ('stake = "side"\nwhile_running = [{ side = "o_camp", amount_bp = 10000 }]\n\n[[town_cards]]',
           'stake = "side"\nmakes = [{ store = "o_dusk", items_per_hour = 1 }]\nwhile_running = [{ side = "o_camp", amount_bp = 10000 }]\n\n[[town_cards]]')
    assert "o_raid_step" in plant(tmp_path, fed)


def test_the_raiders_page_runs_the_raid_and_its_note_comes_with_the_third_stage(tmp_path: Path):
    o = opening_of(tmp_path)
    r = build_rules(o)
    (entry,) = [e for e in o.entries if e.id == "o_raiders"]
    assert entry.runners == ["o_raid"]
    note = (UnlockKind.NOTE, "o_raiders_1")
    assert note not in {(u.kind, u.id) for u in view(played(r, o, 3), r).unlocked}
    assert note in {(u.kind, u.id) for u in view(played(r, o, 6), r).unlocked}
    with_watch = view(played(r, o, 6, *TWO), r).fights
    assert [f.runner for f in with_watch] == ["o_raid"] and with_watch[0].loss_bp == 2500, "the page writes the odds with the watch on"
