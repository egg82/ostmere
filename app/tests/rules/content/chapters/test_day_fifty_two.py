"""Day fifty-two as shipped (week-eight plan items 7 to 12), on the whole content: the camp's chip halves the quarry and
every twin of it, and its cures reach the same lanes as the last chore's, each with its own unlock and no order card; the
dig and the causeway are one order card each, and the dig's step waits on the morning only; the scribe's card is on the
three candidates alone; the raider's step reads the trade's clock; O-split hands each answer's two to its own crew; and
the jobs show their one-off on yes and never queue it. Ids only (CLAUDE.md, "Never spoil the owner")."""
import pytest

from ashfall_app.rules.schema import Opening, load_opening


@pytest.fixture(scope="module")
def opening() -> Opening:
    return load_opening()


def lanes_of(o: Opening, pattern: str) -> set[str]:
    """The lanes a town card's entries name, and the crews its kinds hand it to."""
    crews = {x.kind: x.id for x in o.lanes if x.kind}
    return {lane for tc in o.town_cards if tc.id == pattern
            for lane in (*tc.lanes, *(crews[k] for k in tc.kinds or ()))}


def unlocked_cards(o: Opening, trigger: str) -> set[str]:
    [t] = [t for t in o.triggers if t.id == trigger]
    return {u.id for u in t.outcome.unlocks if u.unlock_kind == "card"}


def test_the_chip_halves_the_quarry_and_every_twin_of_it(opening: Opening):
    quarries = {c.id for c in opening.cards if c.id == "quarry" or c.twin_of == "quarry"}
    assert {"quarry", "n44_quarry", "g_road_quarry"} <= quarries
    [chip] = [c for c in opening.chips if c.id == "camp_choked"]
    assert chip.chore
    assert {(e.id, e.store, e.amount_bp) for e in chip.effects} == {(q, "seam_stone", 5000) for q in quarries}


def test_the_cures_reach_the_last_chores_lanes_each_with_its_own_unlock_and_no_order_card(opening: Opening):
    o = opening
    lanes = lanes_of(o, "{lane}_hang_cloths")
    assert lanes == lanes_of(o, "{lane}_warm_post") and {"n1", "g_field", "g_road"} <= lanes
    assert unlocked_cards(o, "t_camp_choked") == {"hang_cloths", *(f"{x}_hang_cloths" for x in lanes)}
    assert not [x for x in o.order_cards if (x.tap_card or "").endswith("hang_cloths")]


@pytest.mark.parametrize("build, store, cap", [("dig_hall", "stakes", 6), ("causeway", "seam_stone", 12)])
def test_each_build_is_one_order_card(opening: Opening, build: str, store: str, cap: int):
    [card] = [c for c in opening.cards if c.id == build]
    assert card.cap == cap and card.only_player is not None
    assert [(x.store, x.tap_card) for x in opening.order_cards if x.tap_card == build] == [(store, build)]


def test_the_digs_step_waits_on_the_morning_only(opening: Opening):
    [step] = [c for c in opening.cards if c.id == "into_the_dig"]
    assert step.glows and [(q.id, q.value) for q in step.requires] == [("drift_clock", 1088)]


def test_the_scribes_card_is_on_the_three_candidates_alone(opening: Opening):
    [tc] = [tc for tc in opening.town_cards if tc.id == "{lane}_read_pages"]
    assert sorted(tc.lanes) == ["n31", "n32", "n33"] and not tc.kinds
    assert [q.id for q in tc.requires] == ["scribe_{lane}"]
    assert unlocked_cards(opening, "t_v11") >= {"n31_read_pages", "n32_read_pages", "n33_read_pages", "read_pages"}


def test_the_raiders_step_reads_the_trades_clock(opening: Opening):
    steps = [(t.id, t.when.id) for t in opening.triggers
             for m in t.outcome.modifiers if m.target == "threat" and m.id == "raider"]
    assert steps == [("t_v8", "camp_clock")]


def test_o_split_hands_each_answers_two_to_its_own_crew(opening: Opening):
    group = {x.id: x.group for x in opening.lanes}
    [offer] = [x for x in opening.offers if x.id == "o_split"]
    crews = {a.role: {group[j.lane] for j in a.outcome.joins} for a in offer.answers}
    assert crews == {"food": {"g_field"}, "build": {"g_road"}}
    assert all(len(a.outcome.joins) == 2 for a in offer.answers)


@pytest.mark.parametrize("job, card", [("j_dig_ladder", "dig_ladder"), ("j_flats_poles", "flats_poles")])
def test_a_jobs_yes_shows_its_one_off_and_never_queues_it(opening: Opening, job: str, card: str):
    [offer] = [x for x in opening.offers if x.id == job]
    [yes] = [a for a in offer.answers if a.id.endswith("_yes")]
    assert [u.id for u in yes.outcome.unlocks] == [card] and yes.outcome.queues == []
    [no] = [a for a in offer.answers if a.id.endswith("_no")]
    assert no.echo is not None and no.echo.after_h == 8
