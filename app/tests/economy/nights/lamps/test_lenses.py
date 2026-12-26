"""While nobody has said how the road's oil is kept, a dark lamp's lens can crack on the first three nights (EN87)."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Atom, Fact, Name, Op, Value
from ashfall_app.design.effects import Do, Effect, On, Per
from ashfall_app.design.ids import EffectId
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import dawn
from ashfall_app.economy.nights.dawns import Dawn
from tests.economy.small import OPEN, rate, small
from tests.economy.towns import facts_of, holding

DARK: Mapping[Name, Value] = {**OPEN, (Fact.STATE, "road_oil"): "dark"}
WHEN = Atom(Fact.STATE, "road_oil", Op.IS, "dark")


def town_of(chance: Fraction) -> Catalogue:
    return small(rate("v-1/r_dark_crack", On.ODDS, "lens", chance, Per.NIGHT, Do.SET, WHEN, unit="fraction"),
                 rate("v-1/r_dark_lens", On.TIME, "lens", 3, Per.ONCE, Do.SET, WHEN, unit="nights"))


SURE, NEVER = town_of(Fraction(1)), town_of(Fraction(0))
EVEN = town_of(Fraction(1, 2))


def nights(made: Catalogue, looked: tuple[bool, ...], economy: Economy | None = None, facts: Mapping[Name, Value] = DARK,
           seed: int = 7) -> Economy:
    at = economy or holding()
    for looks in looked:
        due = frozenset({Dawn.VISITED} if looks else set[Dawn]())
        at = dawn(replace(at, time=at.time + 86_400), made, facts_of(made, facts), due, seed).economy
    return at


def cracked(economy: Economy) -> set[str]:
    return {name for name in economy.tallies if name.startswith("cracked:")}


def test_three_dark_nights_count_and_a_fourth_does_not_roll() -> None:
    three = nights(SURE, (False, False, False))
    assert three.tallies["dark_nights"] == 3 and not cracked(three)
    fourth = nights(SURE, (True,), three)
    assert fourth.tallies["dark_nights"] == 3 and not cracked(fourth)


def test_each_dark_lamp_rolls_after_a_day_looked_in() -> None:
    assert cracked(nights(SURE, (True,))) == {"cracked:1", "cracked:2"}
    assert cracked(nights(SURE, (False, True))) == {"cracked:1", "cracked:2"}
    assert not cracked(nights(NEVER, (True, True, True)))


def test_a_road_that_is_lit_counts_no_night() -> None:
    lit = nights(SURE, (True,), facts={**OPEN, (Fact.STATE, "road_oil"): "hand"})
    assert "dark_nights" not in lit.tallies and not cracked(lit)


def test_the_same_save_played_twice_is_the_same_and_one_step_is_as_many() -> None:
    once = nights(EVEN, (True, True, True))
    assert once == nights(EVEN, (True, True, True))
    split = nights(EVEN, (True,), nights(EVEN, (True, True)))
    assert split.tallies == once.tallies
    assert len({frozenset(cracked(nights(EVEN, (True,), seed=n))) for n in range(20)}) > 1


def test_the_sheets_numbers_are_the_ones(made: Catalogue) -> None:
    of: Mapping[str, Effect] = {str(i): e for i, e in made.effects.items() if i in (EffectId("v-1/r_dark_crack"), EffectId("v-1/r_dark_lens"))}
    assert of["v-1/r_dark_crack"].amount == Fraction(1, 10) and of["v-1/r_dark_lens"].amount == 3
