"""A rate with a `pool` moves so much in all and no more (format.md, "Rates")."""
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case, Fact, Name, Value
from ashfall_app.design.effects import Effect, On, Per
from ashfall_app.design.ids import EffectId, PersonId
from ashfall_app.economy.plan import plan_of
from ashfall_app.economy.state import Economy
from ashfall_app.economy.limits.pools import POOLED
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import units
from tests.economy.small import DAY, HOUR, OPEN, begun, rate, small, there, through
from tests.economy.towns import holding

DRAW, MOST = "iii-7/r_hoard_draw", "iii-7/r_hoard_most"
HOARD: dict[Name, Value] = {(Fact.OPENED, "iii-7"): True, (Fact.STATE, "hoard_now"): "draw", (Fact.STATE, "thin_still"): True,
                            (Fact.STAGE, "cook_pot"): 1}


def cut_at(made: Catalogue, facts: dict[Name, Value], times: tuple[int, ...]) -> Economy:
    loop = begun(holding(meals=0), made, facts)
    for to in times:
        through(loop, to)
    return loop.economy


def hoard(made: Catalogue, mouths: int) -> Catalogue:
    return replace(made, effects={k: made.effects[EffectId(k)] for k in (DRAW, MOST)}, cards={},
                   people={PersonId(f"m{n}"): (Case(ALWAYS, True),) for n in range(mouths)})


def test_the_real_hoard_goes_into_the_pot_and_stops_at_its_most(made: Catalogue) -> None:
    """Eight mouths eat more in a day than it brings."""
    only = hoard(made, 8)
    whole = cut_at(only, HOARD, (9 * DAY,))
    assert whole.tallies[POOLED + DRAW] == units(288)
    loop = begun(whole, only, HOARD)
    assert not [x for x in loop.now().table.lines if x.source == DRAW]
    assert cut_at(only, HOARD, (1, 5 * HOUR + 7, DAY, 7 * DAY + 77, 7 * DAY + 2000, 9 * DAY)) == whole


def test_what_finds_no_room_is_not_counted_as_moved(made: Catalogue) -> None:
    """One mouth eats less than it brings, so the store fills, and only what is eaten goes on being moved."""
    economy = cut_at(hoard(made, 1), HOARD, (9 * DAY,))
    kept, eaten = economy.stores[StoreId("meals")].start_value, units(9 * 24) // 4
    assert 0 < kept < units(288) - eaten and abs(economy.tallies[POOLED + DRAW] - kept - eaten) < units(1) // 1000, "within a second of it"


def pooled(name: str, amount: int, most: int) -> tuple[Effect, Effect]:
    held = rate(f"{name}_most", On.SHOWN, "meals", most, Per.ONCE)
    return replace(rate(name, On.STORE, "meals", amount), pool=held.id), held


def test_a_pooled_rate_stops_the_moment_its_pool_is_spent() -> None:
    made = small(*pooled("one", 3, 10))
    whole = cut_at(made, OPEN, (10 * HOUR,))
    assert there(whole, "meals") == 10 and whole.tallies[POOLED + "one"] == units(10)


def test_two_pooled_rates_and_two_takers_on_one_store() -> None:
    made = small(*pooled("one", 3, 10), *pooled("two", 1, 4), rate("pot", On.NEED, "meals", 5), rate("salve", On.NEED, "meals", 2))
    whole = cut_at(made, OPEN, (10 * HOUR,))
    assert {k: v for k, v in whole.tallies.items() if k.startswith(POOLED)} == {POOLED + "one": units(10), POOLED + "two": units(4)}
    assert there(whole, "meals") == Fraction(0)
    assert cut_at(made, OPEN, (7, HOUR, 3 * HOUR + 1201, 4 * HOUR, 9 * HOUR, 10 * HOUR)) == whole


def test_every_rate_with_a_pool_runs_evenly(made: Catalogue) -> None:
    """A pool is counted as time passes, so a rate that fires would go past it."""
    assert not fires_past(made)


def fires_past(made: Catalogue) -> list[str]:
    plan = plan_of(made)
    even = {e.id for e in (*plan.even, *plan.nightly)}
    assert plan.pooled
    return sorted(set(plan.pooled) - even)
