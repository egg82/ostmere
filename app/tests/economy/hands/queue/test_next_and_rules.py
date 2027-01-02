"""Where Next meets the rules: an Otherwise rule with nothing to do stands in nobody's way (679), and a rule on two things goes before
Next while both hold (SC75)."""
from dataclasses import replace

import pytest

from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import AmountMark, MixRule, OnStore, Otherwise, Queued, QueuedTap, Rule
from ashfall_app.engine.core.ids import CardId, MixId
from tests.economy.hands.queue.test_hands_queue import cutting, run
from tests.economy.hands.queue.test_queue_passed_over import ROOTS, WOOD, has, lined
from tests.economy.small import HOUR, Played, through
from tests.economy.towns import units

EMPTY = MixRule(Otherwise(), MixId("nothing"))
"""Its mix has no card."""


def under(store: str, over: bool = False) -> OnStore:
    """Far past anything the town comes to: `under` holds all day, and `over` never does."""
    return OnStore(ROOTS if store == "roots" else WOOD, over, AmountMark(units(10**6)), AmountMark(units(2 * 10**6)))


@pytest.mark.parametrize(("entry", "card"), [(cutting(20), "cut"), (run("rest"), "rest"), (QueuedTap(CardId("rest")), "rest")],
                         ids=["a mix", "a run", "a tap"])
def test_an_otherwise_rule_with_an_empty_mix_holds_back_nothing_in_next(entry: Queued, card: str) -> None:
    assert has(through(lined(entry, rules=(EMPTY,)), HOUR)) == card


@pytest.mark.parametrize("entry", [cutting(20), run("rest")], ids=["a mix", "a run"])
def test_a_rule_with_a_condition_over_an_empty_otherwise_rule_still_goes_before_next(entry: Queued) -> None:
    loop = through(lined(entry, rules=(MixRule(under("roots"), MixId("dig")), EMPTY)), HOUR)
    assert has(loop) == "dig" and loop.economy.orders.queue == (entry,)


@pytest.mark.parametrize("entry", [cutting(20), run("rest")], ids=["a mix", "a run"])
@pytest.mark.parametrize(("second", "before"), [(under("wood"), True), (under("wood", over=True), False)], ids=["both hold", "one does not"])
def test_a_rule_on_two_things_goes_before_next_only_while_both_hold(entry: Queued, second: OnStore, before: bool) -> None:
    rules: tuple[Rule, ...] = (MixRule(under("roots"), MixId("dig"), second),)
    loop = through(lined(entry, rules=rules), HOUR)
    assert has(loop) == ("dig" if before else "cut" if entry == cutting(20) else "rest")


@pytest.mark.parametrize("below", [True, False], ids=["under Next", "over Next"])
def test_a_rule_under_next_gathers_while_it_waits_and_gives_it_the_hands_back(below: bool) -> None:
    """Next has a soup that its store is short of, and the rule digs for that store."""
    def night() -> Played:
        loop = lined(run("soup"), rules=(MixRule(under("roots"), MixId("dig")),))
        days = loop.economy.days
        loop.economy = replace(loop.economy, days={**days, PLAYER: replace(days[PLAYER], active=MixId("cut"), under=(0,) if below else ())})
        return loop
    whole, visits, had = through(night(), 12 * HOUR), night(), list[str]()
    for n in range(1, 145):
        now = has(through(visits, n * HOUR // 12))
        had += [now] if now not in had[-1:] else []
    assert had == (["dig", "soup", "dig"] if below else ["dig"]) and len(whole.economy.orders.queue) == (0 if below else 1)
    assert whole.economy == visits.economy
