"""A deleted mix takes the rules that run it with it, and leaves every mix that holds it."""
from dataclasses import replace

from ashfall_app.design.ids import PersonId
from ashfall_app.economy.hands.mixes import delete_mix
from ashfall_app.economy.state import AmountMark, CardShare, Day, Mix, MixRule, MixShare, OnStore, Otherwise, SeasonIs
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from tests.economy.towns import holding

GONE, KEPT, OUTER = MixId("gone"), MixId("kept"), MixId("outer")
DIG = CardShare(CardId("dig"), 2000)
ANN, BO = PersonId("ann"), PersonId("bo")


def test_the_rules_that_run_it_go_and_the_latches_stay_with_their_own_rules():
    low = OnStore(StoreId("wood"), False, AmountMark(1), AmountMark(2))
    high = OnStore(StoreId("clay"), True, AmountMark(4), AmountMark(3))
    rules = (MixRule(low, GONE), MixRule(SeasonIs("wet"), KEPT), MixRule(high, KEPT), MixRule(Otherwise(), GONE))
    mixes = (Mix(GONE, "Gone", (DIG,)), Mix(KEPT, "Kept", (DIG,)))
    economy = replace(holding(), mixes=mixes, days={ANN: Day(GONE, rules, (0, 2)), BO: Day(KEPT)})
    after = delete_mix(economy, GONE)
    assert after.mixes == mixes[1:]
    assert after.days == {ANN: Day(None, rules[1:3], (1,)), BO: Day(KEPT)}


def test_it_leaves_every_mix_that_holds_it_and_that_share_is_idle():
    mixes = (Mix(GONE, "Gone", (DIG,)), Mix(OUTER, "Outer", (DIG, MixShare(GONE, 5000), MixShare(KEPT, 1000))),
             Mix(KEPT, "Kept", (DIG,)))
    after = delete_mix(replace(holding(), mixes=mixes), GONE)
    assert after.mixes == (Mix(OUTER, "Outer", (DIG, MixShare(KEPT, 1000))), mixes[2])
