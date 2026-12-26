"""The `game:` names of the first working and its list."""
from collections.abc import Callable, Mapping
from fractions import Fraction

from ...design.conditions import Fact, Value
from ...design.ids import StateId
from ...design.saying.sums import Answer, NoNumber
from ...design.saying.words import listed
from ..working.chain import Chain, Gets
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


def _on_list(town: TownAsked, thing: str) -> str:
    if (found := town.catalogue.called.get(f"state:on_list_{thing}")) is None:
        raise NoNumber(f"no word for {thing} on a list")
    return found


def _short_on_list(town: TownAsked) -> Answer:
    """What gets less than its whole need today, in the list's order."""
    short = [_on_list(town, fed.thing) for fed in _chain(town).fed if fed.gets is not Gets.WHOLE]
    if not short:
        raise NoNumber("nothing goes short")
    return listed(short)


def _sixth_takes(town: TownAsked) -> Answer:
    """The sheets' `pans` and `watch` stand for whichever thing is fifth."""
    takes = town.facts.value((Fact.STATE, "sixth_takes"))
    if takes in ("pans", "watch"):
        takes = town.facts.value((Fact.STATE, "fifth_is"))
    if not isinstance(takes, str):
        raise NoNumber("nothing would get less")
    return _on_list(town, takes)


WORKING: Mapping[str, Callable[[TownAsked], Answer]] = {
    "lesser_fed": _lesser_fed, "short_if_sick_first": _short_if_sick_first,
    "working_moves": lambda town: _chain(town).moves, "working_takes": _takes,
    "short_on_list": _short_on_list, "sixth_takes_name": _sixth_takes,
}
