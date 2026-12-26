"""The `game:` names of the trade run: what one costs in roots (limits/runs.py), and what its clay is worth."""
from collections.abc import Callable, Mapping
from dataclasses import replace
from fractions import Fraction
from math import ceil

from ...design.conditions import Fact, Name, Value
from ...design.effects import CardTarget, On
from ...design.facts import KeptFacts
from ...design.saying.sums import Answer, NoNumber
from ...engine.core.ids import CardId, StoreId
from ...engine.core.units import QUANTITY_SCALE
from ..limits.runs import DAY, loads_in, price_of, worth
from ..stages import price, under_way
from ..state import CardState
from .asked import TownAsked, amount

RUN, CLAY = CardId("trade_run"), StoreId("clay")


def _price(town: TownAsked, supposed: Mapping[Name, Value]) -> tuple[Fraction, Fraction]:
    facts = town.facts
    assert isinstance(facts, KeptFacts)
    found = price_of(replace(town.at.town, facts=facts.supposing(supposed) if supposed else facts), RUN)
    if found is None:
        raise NoNumber("no price yet")
    return found


def _worth(town: TownAsked, loads: int = 0, seconds: int = 0) -> Fraction:
    found = worth(replace(town.at.town, facts=town.facts), CLAY, loads, seconds)
    if found is None:
        raise NoNumber("clay has no worth yet")
    return found


def _ahead(town: TownAsked) -> Answer:
    """What the first load will be worth on the run after this one: less for what this one pays, and the days between won back."""
    taking = 0
    if not under_way(town.at.town.economy.cards.get(RUN, CardState())):
        taken = price(town.catalogue.cards[RUN], town.facts).get(CLAY, Fraction(0))
        taking = loads_in(town.at.town, RUN, CLAY, int(taken * QUANTITY_SCALE))
    apart = next(e for e in town.catalogue.effects.values() if e.on is On.TIME and e.unit == "days" and CardTarget(RUN) in e.reaches)
    return _worth(town, taking, int(amount(apart) * DAY))


RUNS: Mapping[str, Callable[[TownAsked], Answer]] = {
    # EN88: the roots are rounded up.
    "run_price": lambda town: Fraction(ceil(_price(town, {})[1])),
    "run_price_after": lambda town: Fraction(ceil(_price(town, {(Fact.STATE, "price_way"): "ask"})[1])),
    "run_price_base": lambda town: _price(town, {})[0],
    "clay_worth_first": _worth,
    "clay_worth_second": lambda town: _worth(town, 1),
    "clay_worth_next": _ahead,
}
