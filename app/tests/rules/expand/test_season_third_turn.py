"""A season's turn that returns an earlier season (week-eight-plan item 2), on fixtures/season/seasonthird.toml merged
onto the opening alone: the turn refills the returning season's two chore pools and two gifts, drains the previous
season's two pools and gift each on its own one-item pool, raises one returning pool's cap with a sourced entry and
retires no rule. A previous chip store's drain starts only when its pool stands at 0 (a trigger on the pool, after
the turn): started with the turn, a pool still feeding the chip store leaves it above 0. A rule on each old chip stays
and fires nothing; a rule on each returning chip fires again."""
from pathlib import Path

import pytest

from ashfall_app.engine import (
    AtLeast, CardId, ChipId, Order, Rules, SetOrders, StoreId, StoreValue, TapCard, Unlock, UnlockKind, advance, decide,
    new_save, units, value,
)
from ashfall_app.engine.cards.counts import completions
from ashfall_app.engine.unlocks.gates import shown_chips
from ashfall_app.rules.schema import OPENING, load_opening, to_rules

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "season" / "seasonthird.toml"
TURN, HOUR = 57_600, 3_600
POOLS, CHIP_STORES = ("t_pa", "t_pb", "t_pg"), ("t_ca", "t_cb")
OLD, RETURNING = ("t_chip_a", "t_chip_b"), ("t_chip_r1", "t_chip_r2")
CURE = {"t_ca": "t_cure_a", "t_cb": "t_cure_b", "t_rc1": "t_cure_r1", "t_rc2": "t_cure_r2"}
DRAIN_CB = Unlock(UnlockKind.ACTION, "t_drain_cb")
WITH_TURN = (
    ('{ unlock_kind = "action", id = "t_drain_pg" }', '{ unlock_kind = "action", id = "t_drain_pg" }, { unlock_kind = "action", id = "t_drain_cb" }'),
    ('stores = [{ store = "t_refill_left", items = 1 }', 'stores = [{ store = "t_dcb_left", items = 1 }, { store = "t_refill_left", items = 1 }'),
)
NO_CAP_ENTRY = ((', modifiers = [{ target = "cap", id = "t_r2", kind = "mul_bp", amount_bp = 20000, source = "t_turn_2" }]', ""),)


def rules_of(tmp_path: Path, *edits: tuple[str, str]) -> Rules:
    text = FIXTURE.read_text()
    for old, new in edits:
        assert text.count(old) == 1, f"anchor is not unique: {old!r}"
        text = text.replace(old, new)
    path = tmp_path / FIXTURE.name
    path.write_text(text)
    return to_rules(load_opening(OPENING, (path,)))


def level(r: Rules, t: int, store: str) -> float:
    return value(advance(new_save(r), r, t), r, StoreId(store), t) / units(1)


def shown(r: Rules, t: int) -> set[ChipId]:
    return set(shown_chips(advance(new_save(r), r, t), r))


def rule_on(store: str) -> Order:
    return Order(AtLeast(StoreValue(StoreId(store)), units(3), units(1)), TapCard(CardId(CURE[store])))


def test_each_leftover_is_zero_within_two_hours_and_neither_old_chip_shows_after(tmp_path: Path):
    r = rules_of(tmp_path)
    assert level(r, TURN - 1, "t_pg") == 4 and level(r, TURN - 1, "t_ca") == 4 and level(r, TURN - 1, "t_cb") > 3
    assert {ChipId(c) for c in OLD} <= shown(r, TURN - 1)
    for t in (TURN + 2 * HOUR, TURN + 40 * HOUR):
        assert [level(r, t, s) for s in POOLS + CHIP_STORES] == [0] * 5
        assert not shown(r, t) & {ChipId(c) for c in OLD}


def test_a_chip_stores_drain_waits_for_its_pool_and_started_with_the_turn_it_leaves_the_store_above_zero(tmp_path: Path):
    r = rules_of(tmp_path)
    s = advance(new_save(r), r, TURN + 60)
    assert level(r, TURN + 60, "t_pb") > 100 and DRAIN_CB not in s.unlocked
    assert DRAIN_CB in advance(new_save(r), r, TURN + 2 * HOUR).unlocked
    planted = rules_of(tmp_path, *WITH_TURN)
    assert level(planted, TURN + 40 * HOUR, "t_pb") == 0 and level(planted, TURN + 40 * HOUR, "t_cb") > 0


def test_a_rule_on_each_old_chip_survives_and_fires_nothing_while_a_rule_on_each_returning_chip_fires_again(tmp_path: Path):
    r = rules_of(tmp_path)
    rules = tuple(rule_on(s) for s in ("t_ca", "t_cb", "t_rc1", "t_rc2"))
    s = decide(advance(new_save(r), r, TURN - 60), r, TURN - 60, SetOrders(rules))
    ran = {c: completions(advance(s, r, TURN + 2 * HOUR), r, CardId(c)) for c in CURE.values()}
    late = advance(s, r, TURN + 40 * HOUR)
    assert late.orders == advance(s, r, TURN - 1).orders == rules
    assert {c: completions(late, r, CardId(c)) for c in ("t_cure_a", "t_cure_b")} == {c: ran[c] for c in ("t_cure_a", "t_cure_b")}
    assert all(completions(advance(s, r, TURN - 1), r, CardId(CURE[c])) == 0 for c in ("t_rc1", "t_rc2"))
    assert all(completions(late, r, CardId(CURE[c])) > 0 for c in ("t_rc1", "t_rc2"))


def test_the_returning_chips_show_again_with_no_rule_and_the_turn_retires_none(tmp_path: Path):
    r = rules_of(tmp_path)
    assert not shown(r, TURN - 1) & {ChipId(c) for c in RETURNING}
    assert {ChipId(c) for c in RETURNING} <= shown(r, TURN + 6 * HOUR)
    assert [t.outcome.retire_orders for t in r.triggers if t.id == "t_turn_2"] == [()]


def test_the_sourced_cap_entry_lets_the_returning_pool_hold_more_than_its_base_cap(tmp_path: Path):
    assert 20 < level(rules_of(tmp_path), TURN + HOUR, "t_r2") <= 40
    assert level(rules_of(tmp_path, *NO_CAP_ENTRY), TURN + HOUR, "t_r2") == pytest.approx(20)
