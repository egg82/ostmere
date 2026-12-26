"""How many rules the player has made for a crew (ruling 546a). One that the crew starts with, or that an answer puts in, is not theirs."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.parts.levels import Level, Measures
from ashfall_app.economy.hands.mixes import delete_mix
from ashfall_app.economy.hands.people import day_key
from ashfall_app.economy.orders import RulesSet, ordered
from ashfall_app.economy.state import AmountMark, Day, MixRule, OnStore, Otherwise, Rule
from ashfall_app.design.ids import CrewId
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import units
from tests.economy.hands.test_hands import ANN, CUT, DIG, WALLS, WOOD, crewed, mix, of_crew, town
from tests.economy.levels.test_levels import leveled
from tests.economy.small import Played, counted, small

ALWAYS_CUT = MixRule(Otherwise(), mix("cut").id)
LOW_CUT, LOW_DIG = (MixRule(OnStore(StoreId("wood"), False, AmountMark(units(3)), AmountMark(units(6))), mix(name).id) for name in ("cut", "dig"))


def crew(day: Day | None = None, size: int | None = None) -> Played:
    levels = {f"{who}_{n}": Level(Measures.RULES, who, False, Fraction(n), None) for who in (WOOD, WALLS) for n in (1, 2)}
    made = crewed(small(cards=(of_crew(CUT, WOOD), of_crew(DIG, WALLS)), mouths=1), (WOOD, (ANN,)), (WALLS, ()))
    made = replace(made, crews=tuple(replace(c, size=size) for c in made.crews))
    return town(leveled(made, levels), mix("cut", cut=10_000), mix("dig", dig=10_000), days={WOOD: day} if day else {}, wood=9)


def ruled(loop: Played, *rules: Rule) -> Played:
    loop.economy = ordered(loop.now().town, RulesSet(WOOD, rules))
    return loop


def made(loop: Played) -> int:
    """How many the counts say, up to two."""
    return sum(counted(loop, f"{WOOD}_{n}") is True for n in (1, 2))


def test_the_players_first_rule_counts_for_that_crew_alone() -> None:
    loop = crew()
    assert made(loop) == 0
    assert made(ruled(loop, LOW_CUT)) == 1 and counted(loop, f"{WALLS}_1") is False
    assert made(ruled(loop, LOW_CUT, ALWAYS_CUT)) == 2


@pytest.mark.parametrize("day", [Day(None, (LOW_CUT,)), Day(mix("cut").id, (LOW_CUT, ALWAYS_CUT))])
def test_a_rule_that_a_crew_starts_with_is_not_the_players(day: Day) -> None:
    loop = crew(day)
    assert made(loop) == 0
    assert made(ruled(loop, *reversed(day.rules))) == 0, "sent again, in another order"
    assert made(ruled(loop, *day.rules, LOW_DIG)) == 1


def test_a_rule_that_an_answer_puts_in_is_not_the_players() -> None:
    """It comes in beside one that is, and the page then sends them all back."""
    loop = ruled(crew(), LOW_DIG)
    day = loop.economy.days[WOOD]
    loop.economy = replace(loop.economy, days={WOOD: replace(day, rules=(*day.rules, LOW_CUT))})
    assert made(loop) == 1
    assert made(ruled(loop, LOW_CUT, LOW_DIG)) == 1
    assert made(ruled(loop, LOW_CUT)) == 0


def test_a_rule_goes_with_its_mix_and_the_others_stay_whose_they_were() -> None:
    loop = ruled(crew(Day(None, (LOW_CUT,))), LOW_CUT, LOW_DIG, ALWAYS_CUT)
    assert made(loop) == 2
    loop.economy = delete_mix(loop.economy, mix("cut").id)
    assert loop.economy.days[WOOD].rules == (LOW_DIG,) and made(loop) == 1


def test_773_a_crew_of_one_with_no_mix_left_has_its_rules_counted_on_the_day_it_works_by() -> None:
    """Its only mix deleted, the day is its person's, and so is what its page sets."""
    loop = crew(Day(mix("cut").id), size=1)
    loop.economy = delete_mix(loop.economy, mix("cut").id)
    whose = day_key(loop.now().town, CrewId(WOOD))
    assert whose == ANN and made(loop) == 0
    loop.economy = ordered(loop.now().town, RulesSet(whose, (LOW_DIG,)))
    assert made(loop) == 1 and counted(loop, f"{WALLS}_1") is False
