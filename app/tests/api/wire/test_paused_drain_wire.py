"""The wire's LedgerLine.paused (api/contract/wire/the-client-may.txt): a drain paused dry on a store is served on its line
with what it costs once it resumes and the level it waits for, and the line reads starved while that drain, resumed,
would run the store dry again. Running, the drain is a contribution and paused is empty."""
from ashfall_app import engine as e
from ashfall_app.api import convert
from ashfall_app.api import models as w
from ashfall_app.engine import QUANTITY_SCALE as Q

X = e.StoreId("x")
MAKE, CUT = e.CardId("make"), e.CardId("cut")


def stalled() -> tuple[e.Rules, e.Save]:
    """x (cap 8, one item in) made at 2000 and drawn at 10000, each at half share: cut runs x dry and pauses until an hour
    of its cost (5 items) while make, given cut's share, refills it."""
    cards = (e.CardDef(MAKE, 60, makes=(e.Flow(X, 2000),)), e.CardDef(CUT, 60, costs=(e.Flow(X, 10_000),)))
    rules = e.Rules((e.StoreDef(X, 8 * Q, Q),), (e.SkillDef(e.SkillId("k")),), (), e.PacingCurve((10**15,)), cards=cards)
    e.validate_rules(rules)
    mix = e.Mix(e.MixId("m"), (e.CardShare(MAKE, e.BP // 2), e.CardShare(CUT, e.BP // 2)))
    return rules, e.decide(e.decide(e.new_save(rules), rules, 0, e.SaveMix(mix)), rules, 0, e.SwitchMix(e.MixId("m")))


def _line(save: e.Save, rules: e.Rules) -> w.LedgerLine:
    wire = convert.view(save, e.view(save, rules))
    assert w.View.model_validate(wire.model_dump()) == wire
    return next(ln for ln in wire.ledger if ln.store == "x")


def test_a_running_drain_serves_no_paused():
    rules, s = stalled()
    line = _line(e.advance(s, rules, 100), rules)
    assert line.paused == [] and {c.runner for c in line.contributions} == {"make", "cut"}


def test_a_paused_drain_is_served_with_its_cost_and_level_and_the_line_starved():
    rules, s = stalled()
    line = _line(e.advance(s, rules, 2000), rules)
    assert [c.runner for c in line.contributions] == ["make"] and not line.falling
    assert [p.model_dump(mode="json") for p in line.paused] == [{"runner": "cut", "per_hour": -5000, "resume_at": 5 * Q}]
    assert line.starved
