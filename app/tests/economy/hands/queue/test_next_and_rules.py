"""Where Next meets the rules: an Otherwise rule with nothing to do stands in nobody's way (679), and a rule on two things goes before
Next while both hold (SC75)."""
import pytest

from ashfall_app.economy.state import AmountMark, MixRule, OnStore, Otherwise, Queued, QueuedTap, Rule
from ashfall_app.engine.core.ids import CardId, MixId
from tests.economy.hands.queue.test_hands_queue import cutting, run
from tests.economy.hands.queue.test_queue_passed_over import ROOTS, WOOD, has, lined
from tests.economy.small import HOUR, through
from tests.economy.towns import units

EMPTY = MixRule(Otherwise(), MixId("nothing"))
"""Its mix has no card."""


def under(store: str, over: bool = False) -> OnStore:
    """Far past anything the town comes to: `under` holds all day, and `over` never does."""
    return OnStore(ROOTS if store == "roots" else WOOD, over, AmountMark(units(10**6)), AmountMark(units(2 * 10**6)))


@pytest.mark.parametrize(("entry", "card"), [(cutting(20), "cut"), (run("rest"), "rest"), (QueuedTap(CardId("rest"), 1), "rest")],
                         ids=["a mix", "a run", "a tap"])
def test_an_otherwise_rule_with_an_empty_mix_holds_back_nothing_in_next(entry: Queued, card: str) -> None:
    assert has(through(lined(entry, rules=(EMPTY,)), HOUR)) == card


@pytest.mark.parametrize("entry", [cutting(20), run("rest")], ids=["a mix", "a run"])
def test_a_rule_with_a_condition_under_an_empty_otherwise_rule_still_goes_before_next(entry: Queued) -> None:
    loop = through(lined(entry, rules=(EMPTY, MixRule(under("roots"), MixId("pot")))), HOUR)
    assert has(loop) == "pot" and loop.economy.orders.queue == (entry,)


@pytest.mark.parametrize("entry", [cutting(20), run("rest")], ids=["a mix", "a run"])
@pytest.mark.parametrize(("second", "before"), [(under("wood"), True), (under("wood", over=True), False)], ids=["both hold", "one does not"])
def test_a_rule_on_two_things_goes_before_next_only_while_both_hold(entry: Queued, second: OnStore, before: bool) -> None:
    rules: tuple[Rule, ...] = (MixRule(under("roots"), MixId("pot"), second),)
    loop = through(lined(entry, rules=rules), HOUR)
    assert has(loop) == ("pot" if before else "cut" if entry == cutting(20) else "rest")
