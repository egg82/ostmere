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


def test_the_price_is_full_less_the_sticks_then_the_elders_and_the_shares_of_that(made: Catalogue) -> None:
    half, some = Fraction(1, 2), "second"
    table: list[tuple[dict[str, Value], int, float | Fraction]] = [
        ({}, 60, 60),                                                   # r_price_full
        ({"sacks_way": "each"}, 36, 36),                                # r_price_sticks_each
        ({"sacks_way": some}, 46, 46),                                  # r_price_sticks_some
        ({"sacks_way": "each", "o_sacks": "left"}, 46, 46),             # changed along the way: the same
        ({"sacks_way": "each", "elder": True}, 38, 38),                 # r_price_elder, after the sticks
        ({"sacks_way": some, "elder": True, "pair_at": "town", "season": "drift"}, 48, 48 * 1.13),     # r_price_split
        ({"sacks_way": some, "elder": True, "pair_at": "town", "season": "clear", "pair_out": True}, 48, 48 * 1.13),
        ({"sacks_way": some, "elder": True, "price_way": "ask"}, 48, 48 * (1 + half)),                  # r_price_ask
        ({"sacks_way": some, "elder": True, "price_way": "stand", "refused_runs": 2}, 48, 48 * 1.26),   # r_price_refused
        ({"sacks_way": some, "elder": True, "price_way": "ask", "pair_at": "town", "season": "drift"}, 48, 48 * 1.63),
    ]
    assert [costs(made, **states) for states, _, _ in table] == [(float(base), float(Fraction(str(round(all_, 4))))) for _, base, all_ in table]
