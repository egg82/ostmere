"""`nightly`: "takes that many stones each night while its `when` holds, and the state is whether there were too few"."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Atom, Fact, Name, Value
from ashfall_app.design.ids import StateId
from ashfall_app.design.parts.counted import Heap
from ashfall_app.economy.measures import check
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import dawn
from ashfall_app.engine.core.ids import StoreId
from tests.economy.small import OPEN, begun, counted, small, there
from tests.economy.towns import facts_of, holding

TAKING: Mapping[Name, Value] = {**OPEN, (Fact.SEEN, "lit"): True}


def cold() -> Catalogue:
    made = small(counts=("cold_hearth",))
    state = replace(made.states[StateId("cold_hearth")], nightly=(Atom(Fact.SEEN, "lit"), Fraction(12)))
    return replace(made, states={state.id: state}, heaps={StoreId("heap"): Heap(0, StoreId("stones"))})


def nights(economy: Economy, facts: Mapping[Name, Value] = TAKING) -> tuple[Economy, Value]:
    made = cold()
    economy = dawn(economy, made, facts_of(made, facts), frozenset(), 1).economy
    return economy, counted(begun(economy, made, facts), "cold_hearth")


def held(economy: Economy) -> tuple[Fraction, Fraction]:
    return there(economy, "stones"), there(economy, "heap")


def test_it_is_false_where_there_were_enough_at_home_or_in_the_heap() -> None:
    home, short = nights(holding(stones=12, heap=40))
    assert (held(home), short) == ((0, 40), False)
    both, short = nights(holding(stones=7, heap=7))
    assert (held(both), short) == ((0, 2), False)


def test_too_few_takes_none_and_lasts_until_a_night_with_enough() -> None:
    economy, short = nights(holding(stones=5, heap=6))
    assert (held(economy), short) == ((5, 6), True)
    assert counted(begun(economy, cold(), TAKING), "cold_hearth") is True
    more = replace(economy, stores=holding(stones=12, heap=0).stores)
    assert nights(more)[1] is False


def test_a_night_that_asks_for_none_is_not_short() -> None:
    economy, _ = nights(holding(stones=0, heap=0))
    after, short = nights(economy, OPEN)
    assert (held(after), short) == ((0, 0), False)


def test_every_state_with_a_nightly_is_counted() -> None:
    check(cold())


def test_the_real_hearth_is_banked_the_other_way_after_a_short_night(made: Catalogue) -> None:
    facts: dict[Name, Value] = {(Fact.OPENED, "i-1"): True, (Fact.SEEN, "B5"): True, (Fact.STATE, "bank_way"): "his"}
    for stones, way in ((12, "his"), (11, "hers")):
        economy = dawn(holding(stones=stones, heap=0), made, facts_of(made, facts), frozenset(), 1).economy
        loop = begun(economy, made, facts)
        loop.now()
        assert loop.live.value((Fact.STATE, "bank_now")) == way
