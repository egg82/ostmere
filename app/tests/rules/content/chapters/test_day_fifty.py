"""Day fifty as shipped (week-eight plan items 2, 3, 4 and 10's first job), on the whole content: the turn empties the last
season's leftovers within two hours and refills the returning pools, the snare line and its step have the shapes the
fixtures proved, the fixed notable's card sits on her lane alone, the job shows its one-off on yes and echoes on no, and
the town's name changes at B34. Ids only (CLAUDE.md, "Never spoil the owner")."""
import pytest

from ashfall_app.engine import Rules, StoreId, advance, new_save, units, value
from ashfall_app.rules.schema import Opening, load_opening, to_rules

TURN, HOUR = 4_233_600, 3_600
LEFTOVERS = ("still_left", "damp_left", "film", "damp", "fish_rising")


@pytest.fixture(scope="module")
def opening() -> Opening:
    return load_opening()


@pytest.fixture(scope="module")
def rules(opening: Opening) -> Rules:
    return to_rules(opening)


def levels(r: Rules, t: int, stores: tuple[str, ...]) -> dict[str, float]:
    s = advance(new_save(r), r, t)
    return {k: round(value(s, r, StoreId(k), t) / units(1), 2) for k in stores}


def test_the_turn_empties_the_leftovers_within_two_hours_and_refills_the_returning_pools(rules: Rules):
    before = levels(rules, TURN - HOUR, (*LEFTOVERS, "drift_left", "track_left"))
    assert before["film"] > 0 and before["fish_rising"] > 0 and before["drift_left"] == 0, before
    after = levels(rules, TURN + 2 * HOUR, (*LEFTOVERS, "drift_left", "track_left", "bloom", "bear_sign"))
    assert [after[k] for k in LEFTOVERS] == [0] * len(LEFTOVERS), after
    assert after["drift_left"] > 300 and after["track_left"] == 168, after
    assert (after["bloom"], after["bear_sign"]) == (2000, 6), after


def test_the_line_is_the_players_alone_on_one_order_card_and_its_step_waits_on_the_morning_only(rules: Rules,
                                                                                                opening: Opening):
    [line] = [c for c in opening.cards if c.id == "snare_line"]
    assert line.only_player == "story" and line.cap == 4
    assert [o.tap_card for o in opening.order_cards if o.tap_card == "snare_line"] == ["snare_line"]
    [step] = [c for c in opening.cards if c.id == "walk_the_line"]
    assert step.glows and [(q.id, q.value) for q in step.requires] == [("drift_clock", 1016)]


def test_the_notables_card_is_on_her_lane_alone(rules: Rules):
    assert sorted((str(c.lane), str(c.id)) for c in rules.cards if str(c.id).endswith("_snares")
                  and str(c.lane).startswith("n4")) == [("n43", "n43_snares")]


def test_the_job_shows_its_one_off_on_yes_and_echoes_on_no(opening: Opening):
    [job] = [o for o in opening.offers if o.id == "j_door_sacking"]
    yes, no = (next(a for a in job.answers if a.id == f"j_door_sacking_{w}") for w in ("yes", "no"))
    assert [u.id for u in yes.outcome.unlocks] == ["door_sacking"] and not yes.outcome.queues
    assert no.echo is not None and no.echo.after_h == 8


def test_the_towns_name_changes_at_b34(opening: Opening):
    assert [(lb.after.id, lb.label_key) for lb in opening.town_later_labels][-1] == ("knot_known", "town_title_village")
