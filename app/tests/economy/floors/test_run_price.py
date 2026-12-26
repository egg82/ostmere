"""What a trade run costs in points (iii-8), over the real catalogue."""
from fractions import Fraction

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.economy.limits.runs import price_of
from ashfall_app.engine.core.ids import CardId
from tests.economy.small import begun
from tests.economy.towns import holding

SEEN: dict[Name, Value] = {(Fact.OPENED, "iii-8"): True, (Fact.SEEN, "B35"): True}


def costs(made: Catalogue, **states: Value) -> tuple[float, float]:
    facts = {**SEEN, **{(Fact.STATE, name): value for name, value in states.items()}}
    if not states.pop("elder", False):
        facts[(Fact.DONE, "crack_walk")] = True   # `b35_by` is crack, by its own rule.
    if states.get("season") == "clear":
        facts[(Fact.OPENED, "iii-9")] = True
    found = price_of(begun(holding(), made, facts).now().town, CardId("trade_run"))
    assert found is not None
    return float(found[0]), float(found[1])


def test_the_price_is_full_less_the_notches_over_the_floor_then_the_elders_and_the_shares_of_that(made: Catalogue) -> None:
    half = Fraction(1, 2)
    table: list[tuple[dict[str, Value], int, float | Fraction]] = [
        ({}, 60, 60),                                                   # r_price_full
        ({"notches": 1}, 60, 60),                                       # one notch alone takes nothing off
        ({"notches": 1, "sacks_way": "second"}, 58, 58),               # r_price_notch
        ({"notches": 8}, 44, 44),
        ({"notches": 20}, 36, 36),                                      # r_price_floor
        ({"notches": 20, "elder": True}, 38, 38),                   # r_price_elder, after the floor
        ({"notches": 8, "elder": True, "pair_at": "town", "season": "drift"}, 46, 46 * 1.13),     # r_price_split
        ({"notches": 8, "elder": True, "pair_at": "town", "season": "clear", "pair_out": True}, 46, 46 * 1.13),
        ({"notches": 8, "elder": True, "price_way": "ask"}, 46, 46 * (1 + half)),                  # r_price_ask
        ({"notches": 8, "elder": True, "price_way": "stand", "refused_runs": 2}, 46, 46 * 1.26),   # r_price_refused
        ({"notches": 8, "elder": True, "price_way": "ask", "pair_at": "town", "season": "drift"}, 46, 46 * 1.63),
    ]
    assert [costs(made, **states) for states, _, _ in table] == [(float(base), float(Fraction(str(round(all_, 4))))) for _, base, all_ in table]
