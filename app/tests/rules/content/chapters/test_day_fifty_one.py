"""Day fifty-one as shipped (week-eight plan items 5, 6, 7 and 10's join and second job), on the whole content: the watch
and the lights reach exactly the lanes the go-down card runs on and the crews, each expanded card with its own unlock;
the camp and its step have the shapes the fixtures proved; the trade is the player's alone; the carrier is handed to the
road crew; the camp's clock starts only at B35; and nothing reads the raid's lost tally. Ids only (CLAUDE.md, "Never spoil
the owner")."""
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


def test_the_watch_and_the_lights_are_on_the_go_down_lanes_and_crews_each_with_its_own_unlock(opening: Opening):
    o = opening
    sent = lanes_of(o, "{lane}_go_down")
    assert {"n1", "n23", "g_field", "g_road"} <= sent, sent
    assert lanes_of(o, "{lane}_keep_camp") == sent and lanes_of(o, "{lane}_light_camp") == sent
    assert unlocked_cards(o, "t_camp_half") == {f"{x}_keep_camp" for x in sent}
    assert {f"{x}_light_camp" for x in sent} <= unlocked_cards(o, "t_b35")


def test_the_camp_is_one_order_card_and_its_step_waits_on_the_morning_only(opening: Opening):
    [camp] = [c for c in opening.cards if c.id == "mining_camp"]
    assert camp.cap == 6 and camp.only_player == "project"
    assert [(x.store, x.tap_card) for x in opening.order_cards if x.tap_card == "mining_camp"] == [("iron", "mining_camp")]
    [step] = [c for c in opening.cards if c.id == "go_to_elder"]
    assert step.glows and [(q.id, q.value) for q in step.requires] == [("drift_clock", 1040)]


def test_the_trade_is_the_players_alone(opening: Opening):
    [trade] = [c for c in opening.cards if c.id == "trade_warm"]
    assert trade.only_player == "story"
    assert not [tc for tc in opening.town_cards if tc.id.endswith("_trade_warm")]


def test_the_carrier_is_handed_to_the_road_crew(opening: Opening):
    [lane] = [x for x in opening.lanes if x.id == "n44"]
    assert lane.group == "g_road" and lane.told == "line"
    [join] = [j for t in opening.triggers for j in t.outcome.joins if j.lane == "n44"]
    assert join.own_split is False


def test_the_camps_clock_starts_only_once_the_trade_is_made(opening: Opening):
    starts = [t for t in opening.triggers if any(u.unlock_kind == "action" and u.id == "camp_clock" for u in t.outcome.unlocks)]
    assert [(t.id, t.when.id) for t in starts] == [("t_camp_clock", "warm_trade")]
    assert unlocked_cards(opening, "t_b35") >= {"trade_warm", "light_camp"}


def test_no_beat_reads_the_raids_lost_tally(opening: Opening):
    """A raid pauses while the camp holds no stone, so its tallies are not a clock a beat could wait on (D-298)."""
    reads = [t.id for t in opening.triggers
             for c in (t.when, *t.requires) if getattr(c, "id", None) in ("camp_lost", "camp_fought")]
    assert reads == []
    assert any(getattr(t.when, "id", None) == "knot_clock" for t in opening.triggers), "control: the clock a beat reads"
