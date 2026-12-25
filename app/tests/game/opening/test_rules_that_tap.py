"""In the opening a player's rule can tap a card, at one level of a store and until another (ruling 462)."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Again, ByCrew, Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import PersonTarget
from ashfall_app.design.ids import OPENING, PLAYER
from ashfall_app.economy.state import AmountMark, Day, MixRule, OnStore, Otherwise, Rule, TapRule
from ashfall_app.engine.core.ids import CardId, StoreId
from tests.economy.hands.test_hands import CUT, DIG, POT, job, mix, on, town
from tests.economy.small import HOUR, OPEN, Played, small, there, through
from tests.economy.towns import units

LOW = OnStore(StoreId("wood"), False, AmountMark(units(2)), AmountMark(units(4)))


def opening(card: Card) -> Card:
    return replace(card, stretch=OPENING)


REST = opening(replace(job("rest", 2), stages=None, again=Again.TAP, doer=ByCrew(PersonTarget(PLAYER))))
RACK = opening(replace(job("rack", 3), stages=None, again=Again.TAP, passes=True))
LINE = opening(replace(CUT, work_hh=(Case(ALWAYS, Fraction(3)),)))
MADE = small(cards=(DIG, LINE, REST, RACK))


def ruled(*rules: Rule, wood: int = 2, made: Catalogue = MADE) -> Played:
    return town(made, mix("dig", dig=10_000), days={PLAYER: Day(mix("dig").id, rules)}, wood=wood, facts=OPEN)


def tap(name: str) -> TapRule:
    return TapRule(LOW, CardId(name))


def test_a_line_that_a_rule_taps_has_all_the_hands_from_its_level_until_the_bar_it_is_in_is_full() -> None:
    loop = through(ruled(tap("cut")), 5 * HOUR)
    assert (there(loop.economy, "wood"), there(loop.economy, "stone")) == (5, 2), "at the other level after two hours of a bar of three, and then the mix"
    assert loop.economy.days[PLAYER].on == ()


def test_a_line_that_a_rule_taps_is_run_again_while_the_store_is_short_of_the_other_level() -> None:
    loop = through(ruled(tap("cut"), wood=0), 8 * HOUR)
    assert (there(loop.economy, "wood"), there(loop.economy, "stone")) == (6, 2), "at 3 it begins a second bar"


def test_a_rule_with_a_mix_waits_until_the_store_is_past_its_level() -> None:
    loop = through(town(MADE, mix("cut", cut=10_000), mix("dig", dig=10_000), days={PLAYER: Day(mix("dig").id, (MixRule(LOW, mix("cut").id),))}, wood=2), HOUR)
    assert there(loop.economy, "wood") == 2


def test_a_job_that_a_rule_taps_has_all_the_hands_until_its_bar_is_full_and_is_tapped_again() -> None:
    loop = through(ruled(tap("rest")), HOUR)
    assert on(loop) == {PLAYER: {"rest": 1}} and loop.economy.days[PLAYER].tap == "rest"
    through(loop, 5 * HOUR)
    assert "stone" not in loop.economy.stores and loop.economy.cards[CardId("rest")].stage == 2


def test_a_job_that_passes_is_tapped_and_the_hands_stay_with_the_mix() -> None:
    loop = through(ruled(MixRule(Otherwise(), mix("dig").id), tap("rack")), 4 * HOUR)
    assert there(loop.economy, "stone") == 4 and loop.economy.cards[CardId("rack")].stage == 1
    assert loop.economy.cards[CardId("rack")].work is not None and loop.economy.days[PLAYER].tap is None


def test_a_store_that_falls_sets_a_rule_off_at_the_instant_it_is_at_the_level() -> None:
    rule = TapRule(OnStore(StoreId("roots"), False, AmountMark(units(4)), AmountMark(units(6))), CardId("rack"))
    loop = town(small(cards=(POT, RACK)), mix("pot", pot=10_000), days={PLAYER: Day(mix("pot").id, (rule,))}, roots=8)
    through(loop, 3 * HOUR)
    work = loop.economy.cards[CardId("rack")].ends
    assert work == 5 * HOUR, "two an hour from 8 are 4 at the second hour, and the rack takes three"


def test_over_its_level_a_rule_taps_nothing() -> None:
    loop = through(ruled(tap("rest"), tap("rack"), tap("cut"), wood=3), 2 * HOUR)
    assert there(loop.economy, "stone") == 2 and not {"rest", "rack"} & loop.economy.cards.keys()


def test_a_tap_under_way_finishes_before_a_rule_that_comes_on_and_after_one_that_lets_go() -> None:
    loop = through(ruled(tap("rest")), HOUR)
    day = loop.economy.days[PLAYER]
    loop.economy = replace(loop.economy, days={PLAYER: replace(day, rules=(tap("cut"),), on=())})
    through(loop, 2 * HOUR)
    assert there(loop.economy, "wood") == 2, "the rule is on and the bar goes on to its end"
    through(loop, 3 * HOUR)
    assert there(loop.economy, "wood") == 3


@pytest.mark.parametrize(("rules", "stage"), [((MixRule(Otherwise(), mix("dig").id), tap("rest")), 0), ((tap("rest"), MixRule(Otherwise(), mix("dig").id)), 1)])
def test_the_first_rule_that_holds_has_the_hands(rules: tuple[Rule, ...], stage: int) -> None:
    loop = through(ruled(*rules), 3 * HOUR)
    state = loop.economy.cards.get(CardId("rest"))
    assert (state.stage if state else 0) == stage


@pytest.mark.parametrize("and_when", [None, OnStore(StoreId("stone"), False, AmountMark(units(1)), AmountMark(units(3)))])
@pytest.mark.parametrize("cut", [1, 1800, HOUR, 2 * HOUR, 2 * HOUR + 1, 3 * HOUR, 7 * HOUR])
def test_cut_anywhere_the_save_is_the_same(cut: int, and_when: OnStore | None) -> None:
    def begun() -> Played:
        return ruled(tap("rack"), replace(tap("cut"), and_when=and_when), tap("rest"))
    whole, parts = through(begun(), 8 * HOUR), through(through(begun(), cut), 8 * HOUR)
    assert whole.now().town.economy == parts.now().town.economy
