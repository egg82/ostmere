"""A chip whose effect is a share off one side's strength, with a cure and no order card (week-six plan item 7), on
fixtures/chips/laidup.toml merged onto the opening alone. While the chip shows, the side's fight loses at the halved
side's odds and the other side's at its own; once the store is empty, at full odds. A dressing ends the chip earlier by
its draw. The beat after lands at the clock whether or not a cure ran. The chip is served for the hint dot."""
from pathlib import Path

from ashfall_app.api.service import Game
from ashfall_app.engine import (
    BP, ActionId, CardId, ChipId, FlowKind, RateRef, Rules, Save, SideId, SideStrength, SourceId, StoreId, TapCard,
    Unlock, UnlockKind, advance, ceil_div, decide, explain, new_save,
)
from ashfall_app.engine.cards.cure_reading import cures_chip
from ashfall_app.engine.unlocks.gates import shown_chips
from ashfall_app.engine.unlocks.unlocked import is_unlocked
from ashfall_app.rules.expand.convert import build_rules
from ashfall_app.rules.schema import OPENING, load_opening
from ashfall_app.saves.ruleset import ruleset

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "chips" / "laidup.toml"
CHIP = ChipId("t_laid_up")
HOUR = 3600
HURT_AT = HOUR
"""t_hurt fires an hour in: 48 mend, drained one an hour, so unaided the store is under one, and the chip off, at 48 h."""
SIDE_BASE, THREAT_BASE = 40, 10


def rules() -> Rules:
    return build_rules(load_opening(OPENING, (FIXTURE,)))


def loss_bp(side: int) -> int:
    return ceil_div(BP * THREAT_BASE, THREAT_BASE + side)


def odds(s: Save, r: Rules, raid: str, lost: str) -> int:
    found = [m.amount_bp for m in explain(s, r, RateRef(ActionId(raid), FlowKind.MAKE, StoreId(lost))).muls
             if m.source == SourceId(f"odds:{raid}")]
    assert len(found) == 1
    return found[0]


def at(r: Rules, hours: float, s: Save | None = None) -> Save:
    """The save at `hours` into the game (engine time, not a span)."""
    return advance(new_save(r) if s is None else s, r, int(hours * HOUR))


def shown(s: Save, r: Rules) -> bool:
    return CHIP in shown_chips(s, r)


def dressed(r: Rules) -> Save:
    """One dressing tapped on the hands at 2 h, landed by 2 h 10 min."""
    s = at(r, 2)
    return decide(s, r, s.time, TapCard(CardId("t_dress")))


def test_the_side_aimed_chip_loads_and_both_dressings_cure_it():
    r = rules()
    chip = next(c for c in r.chips if c.id == CHIP)
    assert [(m.target, m.source) for m in chip.effects] == [(SideStrength(SideId("t_watch")), CHIP)]
    assert [c for c in ("t_dress", "t_helper_dress") if cures_chip(r, CardId(c), CHIP)] == ["t_dress", "t_helper_dress"]


def test_while_the_chip_shows_its_side_loses_at_halved_odds_and_the_other_side_at_its_own():
    r = rules()
    s = at(r, 2)
    assert shown(s, r)
    assert odds(s, r, "t_raid_watch", "t_watch_lost") == loss_bp(SIDE_BASE // 2)
    assert odds(s, r, "t_raid_gate", "t_gate_lost") == loss_bp(SIDE_BASE)
    assert loss_bp(SIDE_BASE // 2) > loss_bp(SIDE_BASE)


def test_before_the_hurt_and_once_the_store_is_empty_the_side_fights_at_full_odds():
    r = rules()
    before = at(r, 0.5)
    assert not shown(before, r) and odds(before, r, "t_raid_watch", "t_watch_lost") == loss_bp(SIDE_BASE)
    after = at(r, 50)
    assert not shown(after, r) and odds(after, r, "t_raid_watch", "t_watch_lost") == loss_bp(SIDE_BASE)


def test_the_chip_ends_unaided_once_the_store_is_under_one():
    r = rules()
    assert shown(at(r, 47.9), r) and not shown(at(r, 48.1), r)


def test_a_dressing_ends_the_chip_earlier_by_its_draw():
    """Unaided the store is under one at 48 h; a dressing drawing 8 brings that to 40 h."""
    r = rules()
    s = dressed(r)
    assert shown(at(r, 39.9, s), r) and not shown(at(r, 40.1, s), r)


def test_the_beat_after_lands_at_the_clock_with_no_cure_run_and_with_one():
    r = rules()
    feet = Unlock(UnlockKind.FEATURE, "t_on_feet")
    for start in (new_save(r), dressed(r)):
        before = advance(start, r, HURT_AT + 44 * HOUR - 60)
        assert not is_unlocked(before, r, feet)
        assert is_unlocked(advance(before, r, before.time + 120), r, feet)


def test_the_chip_is_served_for_the_hint_dot_and_not_without_its_field(tmp_path: Path):
    def served(path: Path) -> bool:
        o = load_opening(OPENING, (path,))
        return next(c.chore for c in Game(o, ruleset(o, "test", 1)).content().chip_infos if c.chip == CHIP)

    assert served(FIXTURE) is True
    text = FIXTURE.read_text()
    assert text.count("hint_dot = true\n") == 1
    bare = tmp_path / FIXTURE.name
    bare.write_text(text.replace("hint_dot = true\n", ""))
    assert served(bare) is False
