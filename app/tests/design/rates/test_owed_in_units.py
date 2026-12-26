"""An amount on `hours` that has a unit is owed too (format.md, "Rates"): once, or each time that what it is for comes to be."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Value
from ashfall_app.design.effects import On
from ashfall_app.design.ids import PLAYER, EffectId
from ashfall_app.economy.measures import OIL_LOW, UNLIT
from ashfall_app.economy.plan import plan_of
from tests.design.rates.test_owed_once import HOUR, Facts, at, once, owed
from tests.economy.towns import holding


def also(facts: Facts, fact: Fact, name: str, value: Value = True) -> Facts:
    return {**facts, (fact, name): value}


CASES: tuple[tuple[str, Facts, str | None, int], ...] = (
    ("ii-2/r_book_evening", at("ii-2", o_book="give"), "edward", 4),
    ("ii-7/r_evening_late", at("ii-7", evening_way="give"), None, 48),
    ("iii-4/r_cradle_oliver", at("iii-4", cradle_kind="rocks"), "oliver", 12),
    ("iii-5/r_shift_home", at("iii-5", o_martin_shift="home"), "martin", 12),
    ("iii-9/r_race_once", also(at("iii-9", o_crews="left"), Fact.SEEN, "cork_rolls"), None, 6),
    ("iii-9/r_race_stop", also(at("iii-9", crews_way="one"), Fact.SEEN, "first_race"), None, 6),
    ("iii-9/r_rope_watch", also(at("iii-9"), Fact.DONE, "gate_wider"), None, 12),
    ("iv-5/r_marian_cart", also(at("iv-5", nicholas_is="dead"), Fact.SEEN, "marian_fog"), None, 8),
    ("v-3/r_crew_lit", also(at("v-3", lamps_gone=2), Fact.VISITED, "road_read", 4), "setters", 24),
    ("v-3/r_crew_lit_all", also(at("v-3", lamps_gone=12), Fact.VISITED, "road_read", 4), "setters", 72),
    ("v-5/r_hen_round", at("v-5", o_hen="round"), "stone", 48),
    ("v-6/r_lost_stones", at("v-6", stone_held=True, o_orders="set", night_off="stones"), None, 72),
    ("v-6/r_lost_binding", at("v-6", stone_held=True, o_orders="set", night_off="first"), PLAYER, 24),
)


@pytest.mark.parametrize(("name", "facts", "who", "hours"), CASES, ids=[c[0] for c in CASES])
def test_it_is_owed_once_by_whom_it_names_or_else_by_the_town(made: Catalogue, name: str, facts: Facts, who: str | None, hours: int) -> None:
    opened = {fact: value for fact, value in facts.items() if fact[0] is Fact.OPENED}
    assert not owed(once(made, opened, holding(roots=50)), name)
    town = once(made, facts, holding(roots=50))
    assert [(claim.who, claim.whole) for claim in owed(town, name)] == [(who, hours * HOUR)]
    assert len(owed(once(made, facts, town.economy), name)) == 1


def test_a_setter_owes_the_walk_each_time_the_far_pair_goes_dark(made: Catalogue) -> None:
    name, lit = "iv-7/r_dark_relight", holding(roots=50)
    dark = replace(lit, tallies={**lit.tallies, UNLIT + OIL_LOW: 0})
    assert not owed(once(made, at("iv-7"), lit), name)
    town = once(made, at("iv-7"), dark)
    assert [(claim.who, claim.whole) for claim in owed(town, name)] == [("setters", 12 * HOUR)]
    still = once(made, at("iv-7"), town.economy)
    assert len(owed(still, name)) == 1
    relit = once(made, at("iv-7"), replace(still.economy, tallies=lit.tallies))
    assert len(owed(relit, name)) == 1
    assert len(owed(once(made, at("iv-7"), replace(relit.economy, tallies=dark.tallies)), name)) == 1, "dark until it is walked"
    walked = once(made, at("iv-7"), replace(relit.economy, claims=()))
    again = once(made, at("iv-7"), replace(walked.economy, tallies=dark.tallies))
    assert [(claim.who, claim.whole) for claim in owed(again, name)] == [("setters", 12 * HOUR)]


def test_an_amount_of_nothing_is_read_and_owes_nothing(made: Catalogue) -> None:
    name = "iv-5/r_marian_driven"
    assert made.effects[EffectId(name)].amount == Fraction(0) and EffectId(name) in {e.id for e in plan_of(made).owed_once}
    assert not owed(once(made, also(at("iv-5", post_joined=True), Fact.SEEN, "marian_fog"), holding(roots=50)), name)


@pytest.mark.parametrize("name", ("v-4/r_william_away", "v-5/r_stand_causeway", "v-5/r_stand_near", "v-5/r_stand_second", "v-5/r_stand_far"))
def test_the_days_of_somebody_away_are_only_shown(made: Catalogue, name: str) -> None:
    """517: they are out of the town already, so nothing is owed."""
    effect = made.effects[EffectId(name)]
    assert effect.on is On.SHOWN and effect.id not in {e.id for e in (*plan_of(made).owed_once, *plan_of(made).owed_anew)}
