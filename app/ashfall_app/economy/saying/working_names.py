"""The `game:` names of the first working and its list."""
from collections.abc import Callable, Mapping
from fractions import Fraction

from ...design.conditions import Fact, Value
from ...design.ids import StateId
from ...design.saying.sums import Answer, NoNumber
from ..working.chain import Chain
from ..working.feeding import by_the_order, gets, working
from .asked import TownAsked

FOURTH_AT, FED_SICK, WENT_COLD = StateId("fourth_at"), StateId("fed_sick"), StateId("went_cold")


def _word(town: TownAsked, state: StateId, value: Value) -> str:
    if (found := town.catalogue.called.get(f"value:{state}={value}")) is None:
        raise NoNumber(f"no word for {state}={value}")
    return found


def _lesser_fed(town: TownAsked) -> Answer:
    """What the sick's thing would get at the end of the list (III-7 gap 32)."""
    return _word(town, FED_SICK, gets(town.at.town, FED_SICK, {FOURTH_AT: "last"}))


def _short_if_sick_first(town: TownAsked) -> Answer:
    """What would go cold with the sick's thing at the top of the list."""
    return _word(town, WENT_COLD, by_the_order(town.at.town, WENT_COLD, {FOURTH_AT: "first"}))


def _chain(town: TownAsked) -> Chain:
    if (chain := working(town.at.town)) is None:
        raise NoNumber("no working stands")
    return chain


def _takes(town: TownAsked) -> Answer:
    at = town.facts.value((Fact.STATE, "anchor_at"))
    return sum((fed.takes for fed in _chain(town).fed if fed.thing == at), Fraction(0))


WORKING: Mapping[str, Callable[[TownAsked], Answer]] = {
    "lesser_fed": _lesser_fed, "short_if_sick_first": _short_if_sick_first,
    "working_moves": lambda town: _chain(town).moves, "working_takes": _takes,
}
