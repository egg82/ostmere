"""What a load of clay is worth to a trade run (iii-8): less with each load paid, and back by the day."""

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import BeatId, PersonId
from ashfall_app.economy.limits.runs import worth
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import Sent, apply
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from tests.economy.floors.test_run_price import SEEN
from tests.economy.small import DAY, begun
from tests.economy.towns import facts_of, holding

CLAY = StoreId("clay")
WAY: dict[Name, Value] = {**SEEN, (Fact.SEEN, "price_asked"): True, **{(Fact.STATE, name): value for name, value in (
    ("price_way", "stand"), ("trade_pay", "two"), ("william_is", "town"), ("ralph_is", "town"))}}


def paid_two(made: Catalogue) -> Economy:
    loop = begun(holding(clay=60, roots=100), made, WAY, out=6)
    economy = apply(loop.economy, made, facts_of(made, WAY), (Sent(CardId("trade_run"), (PersonId("william"), PersonId("ralph"))),)).economy
    loop = begun(economy, made, WAY, out=6)
    loop.run(loop.economy.time + 1)
    return loop.economy


def at(made: Catalogue, economy: Economy, days: int = 0, loads: int = 0) -> float:
    town = begun(economy, made, SEEN).now().town
    found = worth(town, CLAY, loads=loads, seconds=days * DAY)
    assert found is not None
    return round(float(found), 2)


def test_the_first_load_is_whole_each_after_it_less_and_what_was_lost_comes_back(made: Catalogue) -> None:
    new = holding()
    assert [at(made, new), at(made, new, loads=1), at(made, new, loads=2)] == [20, 14, 9.8]
    paid = paid_two(made)
    assert paid.stores[CLAY].start_value < holding(clay=60).stores[CLAY].start_value   # the run took its clay
    assert [at(made, paid), at(made, paid, days=1), at(made, paid, days=8)] == [9.8, 11.2, 20]


def first_load(made: Catalogue, clay: int) -> tuple[float, float, float]:
    """The clay and roots left of 60 and 100 as B35 takes its load, and what the next load is worth."""
    facts: dict[Name, Value] = {**SEEN, (Fact.DONE, "crack_walk"): True}
    load = next(move for move in made.beats[BeatId("B35")].moves if move.store == CLAY)
    economy = apply(holding(clay=clay, roots=100), made, facts_of(made, facts), (load,)).economy
    left = (economy.stores[CLAY].start_value / QUANTITY_SCALE, economy.stores[StoreId("roots")].start_value / QUANTITY_SCALE)
    return (*left, at(made, economy))


def test_the_first_runs_roots_are_paid_with_b35s_load_and_it_lowers_the_clays_worth(made: Catalogue) -> None:
    assert [first_load(made, clay) for clay in (60, 12, 0)] == [(36, 60, 14), (0, 50, 20), (0, 40, 20)]
