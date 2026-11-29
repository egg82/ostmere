"""A held store made on the hands and on one fixed lane (week-seven-plan item 6), on fixtures/heldstore/heldstore.toml
merged onto the opening alone, loaded with every check. A hands card and a twin on one authored lane each turn two stores
into a third; nothing takes the third, so it keeps its level across a long advance with no taker running, while a control
store a standing action drains empties over the same advance. The plants are the fixture edited."""
from pathlib import Path

from ashfall_app.engine import QUANTITY_SCALE, CardId, Rules, Save, StoreId, TapCard, advance, decide, new_save, value_at, view
from ashfall_app.rules.checks.run import check_opening
from ashfall_app.rules.expand.convert import build_rules
from ashfall_app.rules.schema import OPENING, load_opening

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "heldstore" / "heldstore.toml"
HANDS, TWIN = CardId("h_bind"), CardId("h_helper_bind")
HOUR = 3600
MADE = 3 * 2 * QUANTITY_SCALE
"""Each card run once, three warm stones each."""
LONG = 90 * 24 * HOUR
"""Ninety days: the control store's twelve items are gone in twelve hours."""
DECAY = '\n[[standing]]\nid = "h_fade"\nlabel_key = "h_a_dry"\ncosts = [{ store = "h_warm", items_per_hour = 1 }]\n'
UNLOCK_FADE = '{ unlock_kind = "action", id = "h_dry" },'


def rules_of(tmp_path: Path, *edits: tuple[str, str]) -> Rules:
    """The fixture with each (old, new) replaced, old unique, loaded with every check and built."""
    text = FIXTURE.read_text()
    for old, new in edits:
        assert text.count(old) == 1, f"anchor is not unique: {old!r}"
        text = text.replace(old, new)
    path = tmp_path / FIXTURE.name
    path.write_text(text)
    o = load_opening(OPENING, (path,))
    check_opening(o)
    return build_rules(o)


def planted(tmp_path: Path) -> Rules:
    """The held store drained by a standing action, unlocked beside the control's."""
    return rules_of(tmp_path, ("[[lanes]]", DECAY + "\n[[lanes]]"), (UNLOCK_FADE, UNLOCK_FADE + ' { unlock_kind = "action", id = "h_fade" },'))


def stored(s: Save, r: Rules, store: str) -> int:
    return value_at(next(x.segment for x in view(s, r).ledger if x.store == StoreId(store)), s.time)


def made(r: Rules) -> Save:
    """The hands' card tapped once and the lane's card left to its lane: two of each input in all, so each runs once; the
    held store as made, with no taker running."""
    s = decide(advance(new_save(r), r, 10), r, 10, TapCard(HANDS))
    return advance(s, r, 2 * HOUR)


def test_both_cards_turn_two_stores_into_the_held_store_the_twin_on_one_authored_lane(tmp_path: Path):
    r = rules_of(tmp_path)
    cards = {c.id: c for c in r.cards}
    for c in (HANDS, TWIN):
        assert sorted(str(i.store) for i in cards[c].inputs) == ["h_char", "h_ruddle"], c
        assert [(str(o.store), o.quantity) for o in cards[c].outcome.stores] == [("h_warm", 3 * QUANTITY_SCALE)], c
    s = made(r)
    assert stored(s, r, "h_warm") == MADE


def test_the_held_store_keeps_its_level_over_a_long_advance_and_the_control_store_does_not(tmp_path: Path):
    r = rules_of(tmp_path)
    s = made(r)
    level = stored(s, r, "h_warm")
    assert level == MADE
    later = advance(s, r, s.time + LONG)
    assert stored(later, r, "h_warm") == level, "nothing takes it: it holds"
    assert stored(s, r, "h_damp") > 0 and stored(later, r, "h_damp") == 0, "the control drains over the same advance"


def test_a_standing_action_draining_the_held_store_is_seen_as_loss(tmp_path: Path):
    """The plant: the same fixture with a taker added, and the same reading goes red."""
    r = planted(tmp_path)
    s = made(r)
    later = advance(s, r, s.time + LONG)
    assert stored(later, r, "h_warm") < stored(s, r, "h_warm"), "with a taker running the level falls"
