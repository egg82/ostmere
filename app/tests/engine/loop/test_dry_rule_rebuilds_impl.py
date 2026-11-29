"""The dry rule's cost, as built (engine design/modifiers/entries-held.txt, "Pause"): it pauses one consumer at a time and reads the store's
net after each, but rebuilds the save once, when it is done."""
import pytest

from ashfall_app.engine import (
    BP, QUANTITY_SCALE as Q, ActionId, Amount, CardDef, CardId, CardShare, Flow, Mix, MixId, Outcome, PacingCurve,
    Rules, Save, SaveMix, SkillDef, SkillId, StandingDef, StoreDef, StoreId, SwitchMix, advance, decide, new_save,
    next_event, per_hour, segment, validate_rules,
)
from ashfall_app.engine.loop import handlers

X = StoreId("x")
EATERS = tuple(ActionId(f"eat{i}") for i in range(5))


def world() -> tuple[Rules, Save]:
    """x starts at one item, made at half an item an hour and eaten by five standing actions at a quarter each: it
    empties at 4,800 s, and pausing the last three eaters brings its net to 0."""
    standing = (StandingDef(ActionId("make"), (Flow(X, per_hour(1) // 2),), ()),
                *(StandingDef(a, (), (Flow(X, per_hour(1) // 4),)) for a in EATERS))
    r = Rules(stores=(StoreDef(X, 100 * Q, Q),), skills=(SkillDef(SkillId("k")),), standing=standing,
              curve=PacingCurve((10**15,)), cards=())
    validate_rules(r)
    return r, new_save(r)


def test_the_dry_rule_pauses_the_last_three_eaters_and_holds_x_at_0():
    r, s = world()
    s = advance(s, r, 4800)
    assert [p.runner for p in s.pauses] == list(EATERS[2:])
    assert segment(s, r, X).start_value == 0 and segment(s, r, X).rate == 0


def test_pausing_three_consumers_rebuilds_the_save_once(monkeypatch: pytest.MonkeyPatch):
    r, s = world()
    s = advance(s, r, 4799)
    calls: list[int] = []
    real = handlers.rebuild

    def counted(save: Save, rules: Rules) -> Save:
        calls.append(save.time)
        return real(save, rules)

    monkeypatch.setattr(handlers, "rebuild", counted)
    s = advance(s, r, 4800)
    assert len(s.pauses) == 3
    assert calls == [4800]


MAKER = CardId("maker")


def lump_world() -> tuple[Rules, Save]:
    """As world, but x is made by a mixed card's outcome, an item every two hours: a lump line, which moves x by the
    card's work, so the store's net after a pause needs that card's work too."""
    eaters = tuple(StandingDef(a, (), (Flow(X, per_hour(1) // 4),)) for a in EATERS)
    maker = CardDef(MAKER, 7200, outcome=Outcome(stores=(Amount(X, Q),)))
    r = Rules(stores=(StoreDef(X, 100 * Q, Q),), skills=(SkillDef(SkillId("k")),), standing=eaters,
              curve=PacingCurve((10**15,)), cards=(maker,))
    validate_rules(r)
    s = decide(new_save(r), r, 0, SaveMix(Mix(MixId("m"), (CardShare(MAKER, BP),))))
    return r, decide(s, r, 0, SwitchMix(MixId("m")))


def test_pausing_consumers_of_a_store_a_lump_line_moves_rebuilds_the_save_once(monkeypatch: pytest.MonkeyPatch):
    r, s = lump_world()
    empty = next_event(s, r)
    assert empty is not None
    s = advance(s, r, empty.time - 1)
    calls: list[int] = []
    real = handlers.rebuild

    def counted(save: Save, rules: Rules) -> Save:
        calls.append(save.time)
        return real(save, rules)

    monkeypatch.setattr(handlers, "rebuild", counted)
    s = advance(s, r, empty.time)
    assert [p.runner for p in s.pauses] == list(EATERS[2:])
    assert calls == [empty.time]
