"""What a trade run takes from the stores (EN88): the clay its card says, and roots for what that clay isn't worth of the price."""
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.economy.cardlife import one_round
from ashfall_app.economy.cardlife.piles import wanting
from ashfall_app.economy.cards import Wait, asks, waits
from ashfall_app.economy.saying.asked import TownAsked
from ashfall_app.economy.saying.run_names import RUNS
from ashfall_app.economy.stores import Town
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from tests.economy.floors.test_run_price import SEEN
from tests.economy.small import begun
from tests.economy.towns import holding

RUN, ROOTS = CardId("trade_run"), StoreId("roots")


def town_of(made: Catalogue, roots: int, states: dict[str, Value]) -> Town:
    """What the working feeds is told over the top, as it is not worked out here from the chain."""
    facts: dict[Name, Value] = {**SEEN, (Fact.SEEN, "price_asked"): True, (Fact.DONE, "crack_walk"): True}
    facts |= {(Fact.STATE, name): value for name, value in ({"price_way": "stand"} | states).items()}
    town = begun(holding(clay=60, roots=roots), made, facts).now().town
    told: dict[Name, Value] = {name: value for name, value in facts.items() if name[1] in ("fifth_is", "fed_trade")}
    return replace(town, facts=town.facts.supposing(told)) if told else town


def takes(made: Catalogue, roots: int = 200, **states: Value) -> tuple[dict[str, float], bool]:
    """What the run takes, and whether the stores are short of it."""
    town = town_of(made, roots, states)
    card = made.cards[RUN]
    return {str(s): n / QUANTITY_SCALE for s, n in asks(town, card, None).items()}, Wait.PILE in waits(town, card)


def test_the_roots_are_the_price_less_what_each_load_is_worth_rounded_up_once(made: Catalogue) -> None:
    assert [takes(made, trade_pay=pay)[0] for pay in ("roots", "one", "two")] == [
        {"roots": 60}, {"clay": 24, "roots": 40}, {"clay": 48, "roots": 26}]
    split = takes(made, trade_pay="two", pair_at="town", season="drift")[0]   # 60 x 1.13 - 20 - 14 = 33.8
    assert split == {"clay": 48, "roots": 34}
    whole = takes(made, trade_pay="roots", notches=5, sacks_way="second", refused_runs=2)[0]   # 50 x 1.26 is 63
    assert whole == {"roots": 63}


def test_a_run_short_of_its_roots_waits(made: Catalogue) -> None:
    assert [takes(made, roots=n, trade_pay="one")[1] for n in (39, 40)] == [True, False]


BED: dict[str, Value] = {"fifth_is": "bed", "fed_trade": "whole"}


def said(made: Catalogue, **states: Value) -> tuple[object, ...]:
    """The roots the run takes, what the card's bars have, what its pile wants, and what the words say it costs now and would after."""
    town = town_of(made, 0, states)
    line, pile = one_round.takes(town, made.cards[RUN]).get(ROOTS, 0), wanting(town).get((RUN, ROOTS), 0)
    words, after = (RUNS[name](TownAsked(town.economy, made, town.facts)) for name in ("run_price", "run_price_after"))
    taken = asks(town, made.cards[RUN], None).get(ROOTS, 0)
    return taken / QUANTITY_SCALE, line / QUANTITY_SCALE, pile / QUANTITY_SCALE, words, after


def test_the_beds_roots_come_off_what_every_run_takes_and_not_off_the_price_said(made: Catalogue) -> None:
    table: list[tuple[dict[str, Value], int, int]] = [
        ({}, 60, 60), (BED, 48, 60), (BED | {"fed_trade": "lesser"}, 54, 60),
        (BED | {"fed_trade": "cold"}, 60, 60), (BED | {"fifth_is": "pans"}, 60, 60),
        ({"refused_runs": 1}, 68, 68), (BED | {"refused_runs": 1}, 56, 68), (BED | {"fed_trade": "lesser", "refused_runs": 1}, 62, 68),   # 60 x 1.13
        ({"refused_runs": 2}, 76, 76), (BED | {"refused_runs": 2}, 64, 76), (BED | {"fed_trade": "lesser", "refused_runs": 2}, 70, 76),   # 60 x 1.26
    ]
    found = [said(made, trade_pay="roots", **states) for states, _, _ in table]
    assert [f[:4] for f in found] == [(taken, taken, taken, price) for _, taken, price in table]
    assert [f[4] for f in found[:5]] == [90] * 5   # r_price_ask, with no bed off it


def test_the_bed_comes_off_before_the_one_rounding_and_never_below_none(made: Catalogue) -> None:
    split = takes(made, trade_pay="two", pair_at="town", season="drift", fifth_is="bed", fed_trade="whole")[0]   # 60 x 1.13 - 20 - 14 - 12 = 21.8
    assert split == {"clay": 48, "roots": 22}
    assert takes(made, trade_pay="two", notches=20, sticks_why="second", fifth_is="bed", fed_trade="whole")[0] == {"clay": 48}   # 36 - 20 - 14 - 12
