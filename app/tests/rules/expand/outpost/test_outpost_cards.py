"""An outpost and its cards (week-eight-plan item 5), on fixtures/outpost/outpost.toml merged onto the opening alone: a
staged hands build run by its order card, whose third stage unlocks the feature a raid reads and the watch town cards and whose
last stage opens the outpost's cards, a glowing step on a morning clock and a map stamp. The crew card fans out by kind, one
named lane makes the same from food, and the watch is on every lane the raid reads, holding the side while it runs, left out
on the cast lane. The plants are the fixture edited."""
from dataclasses import replace
from pathlib import Path

import pytest

from ashfall_app.api.service import Game
from ashfall_app.engine import BP, QUANTITY_SCALE, CardId, Rules, Save, WhileRunning, advance, view
from ashfall_app.rules.expand.convert import build_rules
from ashfall_app.saves.ruleset import ruleset

from tests.rules.expand.outpost.outpost_world import HOUR, LANES, cards, features, only_joining, opening_of, played, rules_of

QUARRY_CARDS = ("o_quarry", "o_n_o_quarry", "o_crew_o_quarry")
STEP = 'when = { test = "at_least", subject_kind = "card_count", id = "o_camp", value = 3 }'
LATE_STEP = STEP.replace("value = 3", "value = 4")
CAST_LANE_OUT = 'id = "o_scout_{lane}", value = 0 }]\npresentation = "action"\nlabel_key = "o_c_watch"'
CAST_LANE_IN = 'id = "o_scout_{lane}", value = 1 }]\npresentation = "action"\nlabel_key = "o_c_watch"'


def completions(s: Save, r: Rules) -> int:
    v = view(s, r)
    return next(c.completions for c in (*v.cards, *v.completed) if c.card == "o_camp")


def stages(tmp_path: Path, *edits: tuple[str, str]) -> list[tuple[int, set[str], set[str]]]:
    """Each half hour of play to fourteen hours: the build's completions, the features held, the cards shown."""
    o = opening_of(tmp_path, *edits)
    r = build_rules(o)
    out: list[tuple[int, set[str], set[str]]] = []
    s = played(r, o, 0)
    for step in range(1, 29):
        s = advance(s, r, step * HOUR // 2)
        out.append((completions(s, r), features(s, r), set(cards(s, r))))
    return out


def test_the_third_stage_unlocks_the_raids_feature_and_the_last_opens_the_outpost(tmp_path: Path):
    seen = stages(tmp_path)
    assert {n for n, _, _ in seen} == {0, 1, 2, 3, 4, 5, 6}, "every stage is reached"
    for n, held, shown in seen:
        assert ("o_camp_half" in held) == (n >= 3), n
        assert ("o_camp_built" in held) == (n >= 6), n
        assert {"o_elder", *QUARRY_CARDS} & shown == ({"o_elder", *QUARRY_CARDS} if n >= 6 else set()), n


def test_a_plant_moving_the_feature_to_the_fourth_stage_turns_the_reading_red(tmp_path: Path):
    seen = stages(tmp_path, (STEP, LATE_STEP))
    assert any(("o_camp_half" in held) != (n >= 3) for n, held, _ in seen)


def test_the_glowing_step_waits_on_a_morning_and_lands_its_step(tmp_path: Path):
    o = opening_of(tmp_path)
    r = build_rules(o)
    s = played(r, o, 12)
    step = cards(s, r)["o_elder"]
    assert next(c for c in r.cards if c.id == "o_elder").glows
    assert completions(s, r) == 6 and s.time == 12 * HOUR
    assert step.blocker is None, "the morning is twelve hours of the clock, and the last stage is shut by then"
    early = played(r, o, 11)
    blocker = cards(early, r)["o_elder"].blocker
    assert blocker is not None and blocker.ready_at == 12 * HOUR


def test_the_crew_card_fans_out_by_kind_and_one_named_lane_makes_the_same_from_food(tmp_path: Path):
    r = rules_of(tmp_path)
    by_id = {str(c.id): c for c in r.cards}
    assert {c for c in by_id if c.endswith("_o_quarry")} == set(QUARRY_CARDS[1:]), "the crew and the named lane, no person else"
    for c in QUARRY_CARDS:
        assert [(str(x.store), x.quantity) for x in by_id[c].outcome.stores] == [("o_seam", 3 * QUANTITY_SCALE)], c
    assert [str(i.store) for i in by_id["o_n_o_quarry"].inputs] == ["o_bread"]
    assert [str(i.store) for i in by_id["o_crew_o_quarry"].inputs] == ["o_bread"]
    assert by_id["o_quarry"].inputs == ()


def holds(r: Rules, card: str) -> list[tuple[str, int]]:
    return [(str(w.side), w.amount_bp) for w in next(c for c in r.cards if c.id == CardId(card)).while_running
            if isinstance(w, WhileRunning)]


def test_the_watch_is_on_every_lane_the_raid_reads_and_the_crews_and_holds_the_side(tmp_path: Path):
    r = rules_of(tmp_path)
    watch = {c.id for c in r.cards if c.id.endswith("_o_watch")}
    assert watch == {"o_a_o_watch", "o_b_o_watch", "o_c_o_watch", "o_m_o_watch", "o_crew_o_watch"}
    assert all(holds(r, c) == [("o_camp", BP)] for c in watch)


def test_a_running_watch_lists_its_hold_in_the_sides_strength(tmp_path: Path):
    o = opening_of(tmp_path)
    r = build_rules(o)
    s = played(r, o, 6, "o_b_o_watch")
    (held,) = [h for h in view(s, r).held if h.card == "o_b_o_watch"]
    assert held.share_bp == BP and [(str(m.source), m.amount_bp) for m in held.entries] == [("held:o_b_o_watch", BP)]
    (fight,) = view(s, r).fights
    assert "held:o_b_o_watch" in {str(m.source) for m in fight.power.adds}


@pytest.mark.parametrize("lane", LANES)
def test_the_cast_lane_has_no_watch_card_and_every_other_lane_has_one(tmp_path: Path, lane: str):
    o = opening_of(tmp_path, *only_joining(lane))
    r = build_rules(o)
    s = played(r, o, 6)
    assert features(s, r) >= {f"o_scout_{lane}", "o_camp_half"}
    blocked = {c for c in cards(s, r) if c.endswith("_o_watch") and cards(s, r)[c].blocker is not None}
    assert blocked == {f"{lane}_o_watch"}


def test_a_plant_requiring_the_feature_at_least_turns_the_reading_red(tmp_path: Path):
    o = opening_of(tmp_path, *only_joining("o_a"), (CAST_LANE_OUT, CAST_LANE_IN))
    r = build_rules(o)
    s = played(r, o, 6)
    blocked = {c for c in cards(s, r) if c.endswith("_o_watch") and cards(s, r)[c].blocker is not None}
    assert blocked != {"o_a_o_watch"}


def test_the_map_stamp_is_placed_at_the_finish(tmp_path: Path):
    o = opening_of(tmp_path)
    r = build_rules(o)
    (place,) = [p for p in Game(o, replace(ruleset(o, "test", 1))).content().places if p.place == "o_outpost"]
    assert (place.reveal.category.value, place.reveal.id) == ("feature", "o_camp_built")
    assert "o_camp_built" not in features(played(r, o, 8), r) and completions(played(r, o, 8), r) == 5
    assert place.reveal.id in features(played(r, o, 12), r)
