"""The `game:` names of the trade run: what one costs in roots (limits/runs.py), and what its clay is worth."""
from collections.abc import Callable, Mapping
from dataclasses import replace
from fractions import Fraction
from math import ceil

from ...design.conditions import Fact, Name, Value
from ...design.effects import CardTarget, On
from ...design.facts import KeptFacts
from ...design.saying.sums import Answer, NoNumber
from ...design.saying.words import nearest
from ...engine.core.ids import CardId
from ...engine.core.units import QUANTITY_SCALE
from ..limits.runs import CLAY, DAY, loads_in, price_of, worth
from ..stages import price, under_way
from ..state import CardState
from .asked import TownAsked, amount

RUN = CardId("trade_run")
SACKS_A_LOAD = 4
"""The sheets' own words for the fill (chatter.3389)."""


def _price(town: TownAsked, supposed: Mapping[Name, Value]) -> tuple[Fraction, Fraction]:
    facts = town.facts
    assert isinstance(facts, KeptFacts)
    found = price_of(replace(town.at.town, facts=facts.supposing(supposed) if supposed else facts), RUN)
    if found is None:
        raise NoNumber("no price yet")
    return found


def _worth(town: TownAsked, loads: int = 0, seconds: int = 0, before: int = 0) -> Fraction:
    found = worth(replace(town.at.town, facts=town.facts), CLAY, loads, seconds, before)
    if found is None:
        raise NoNumber("clay has no worth yet")
    return found


def _ahead(town: TownAsked) -> Fraction:
    """What a first load is worth as the run after this one goes. With one under way its loads are off, and it wins back until the
    next goes. With none, the next goes at a tap: this run's loads off, and then the days between won back."""
    apart = next(e for e in town.catalogue.effects.values() if e.on is On.TIME and e.unit == "days" and CardTarget(RUN) in e.reaches)
    between, economy = int(amount(apart) * DAY), town.at.town.economy
    state = economy.cards.get(RUN, CardState())
    if under_way(state):
        assert state.trip is not None
        return _worth(town, before=max(0, state.trip.left_at + between - economy.time))
    taken = price(town.catalogue.cards[RUN], town.facts).get(CLAY, Fraction(0))
    return _worth(town, loads_in(town.at.town, RUN, CLAY, int(taken * QUANTITY_SCALE)), between)


def _roots(worth_of: Callable[[TownAsked], Fraction]) -> Callable[[TownAsked], Answer]:
    """Said in whole roots, to the nearest. What a run takes is counted from the worth itself (limits/runs.py)."""
    return lambda town: Fraction(nearest(worth_of(town)))


def _sacks(town: TownAsked) -> Answer:
    taken = price(town.catalogue.cards[RUN], town.facts).get(CLAY, Fraction(0))
    return Fraction(SACKS_A_LOAD * loads_in(town.at.town, RUN, CLAY, int(taken * QUANTITY_SCALE)))


RUNS: Mapping[str, Callable[[TownAsked], Answer]] = {
    # EN88: the roots are rounded up.
    "run_price": lambda town: Fraction(ceil(_price(town, {})[1])),
    "run_price_after": lambda town: Fraction(ceil(_price(town, {(Fact.STATE, "price_way"): "ask"})[1])),
    "run_price_base": lambda town: _price(town, {})[0],
    "clay_worth_first": _roots(_worth),
    "clay_worth_second": _roots(lambda town: _worth(town, 1)),
    "clay_worth_next": _roots(_ahead),
    "trade_clay_sacks": _sacks,
}
