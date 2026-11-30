"""The reserve rule beside another rule of the player's on the same store (tests/dayone/player/sinks.py, reserve_rule), on
the fixture chapter with fights: a rule that refills the store acts first, a rule that does not keeps the reserve above it."""
import pytest

from ashfall_app.engine import AtMost, Order, SetOrders, StoreValue, TapCard, decide, new_save, units, view
from tests.banked.chapter import COMFORT, FIGHTING, GATHER, HOUR, WOOD, rules
from tests.dayone.player.sinks import reserve_rule

TRIP = FIGHTING.trips[0]


def beside(other: Order) -> Order | None:
    r = rules(fights=True)
    s = decide(new_save(r), r, HOUR, SetOrders((other,)))
    return reserve_rule(view(s, r), r, s, TRIP)


@pytest.mark.xfail(strict=True, reason="the reserve is raised above a refill rule, so every refill switches the mix twice")
def test_a_rule_that_refills_the_store_acts_before_the_reserve():
    refill = Order(AtMost(StoreValue(WOOD), units(5), units(10)), TapCard(GATHER))
    rule = beside(refill)
    assert rule is not None and isinstance(rule.when, AtMost) and isinstance(refill.when, AtMost)
    assert rule.when.value < refill.when.value


def test_a_rule_that_does_not_refill_the_store_keeps_the_reserve_above_it():
    other = Order(AtMost(StoreValue(WOOD), units(5), units(10)), TapCard(COMFORT))
    rule = beside(other)
    assert rule is not None and isinstance(rule.when, AtMost) and isinstance(other.when, AtMost)
    assert rule.when.value > other.when.value
