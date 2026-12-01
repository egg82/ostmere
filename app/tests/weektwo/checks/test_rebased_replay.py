"""The rebased replay (tests/weektwo/rebased.py) skips a player tap the old rules refuse, as an old-build player's refused
tap would have been, and counts it. Ids only."""
from ashfall_app.engine import (
    CardDef, CardId, Flow, PacingCurve, Rules, StoreDef, StoreId, TapCard,
    advance, validate_rules,
)
from ashfall_app.engine.orders.sharelevels import Q
from tests.weektwo.rebased import replayed

X = StoreId("x")
A, B = CardId("a"), CardId("b")


def old_rules() -> Rules:
    """Two cards on the hands lane, each a hundred seconds of work."""
    r = Rules(stores=(StoreDef(X, 100 * Q, 0),), skills=(), standing=(), curve=PacingCurve((10**9 * Q,)),
              cards=(CardDef(A, 100, makes=(Flow(X, Q),)), CardDef(B, 100)))
    validate_rules(r)
    return r


def test_a_tap_the_old_rules_refuse_is_skipped_and_counted():
    r = old_rules()
    log = [(0, 0, TapCard(A)), (50, 1, TapCard(B)), (150, 2, TapCard(B))]
    found = replayed(log, 300, r)
    assert found.skipped == ((50, B),)
    assert found.save == advance(replayed(log[:1] + log[2:], 300, r).save, r, 300)

