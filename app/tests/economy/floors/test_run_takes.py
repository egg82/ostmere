"""What a trade run takes from the stores (EN88): the clay its card says, and roots for what that clay isn't worth of the price."""
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.economy.cards import Wait, asks, waits
from ashfall_app.engine.core.ids import CardId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from tests.economy.floors.test_run_price import SEEN
from tests.economy.small import begun
from tests.economy.towns import holding

RUN = CardId("trade_run")


def takes(made: Catalogue, roots: int = 200, **states: Value) -> tuple[dict[str, float], bool]:
    """What the run takes, and whether the stores are short of it."""
    facts: dict[Name, Value] = {**SEEN, (Fact.SEEN, "price_asked"): True, (Fact.DONE, "crack_walk"): True}
    facts |= {(Fact.STATE, name): value for name, value in ({"price_way": "stand"} | states).items()}
    town = begun(holding(clay=60, roots=roots), made, facts).now().town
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
