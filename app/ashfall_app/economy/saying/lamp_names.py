"""The `game:` names of the road's lamps."""
from collections.abc import Callable, Mapping
from fractions import Fraction

from ...design.cards import SetTo
from ...design.conditions import Fact
from ...design.facts import KeptFacts
from ...design.ids import EffectId
from ...design.saying.sums import Answer, NoNumber
from ...design.saying.words import SAID
from ...engine.core.ids import CardId
from ..hands.claims import number_for
from ..nights.bound import price
from ..nights.counted import BOUND, STRETCHES
from ..settling.counts import BEACON_SHARE, FAR_PAIR, FILL_IN, standing
from ..stores import acts
from .asked import TownAsked, amount
from .lamp_dark import DARK, lamp_said

SECOND_WORKING = EffectId("iv-7/r_beacon_second")
LODGE_SHARE = EffectId("iv-7/r_lodge_share")


def _facts(town: TownAsked) -> KeptFacts:
    assert isinstance(town.facts, KeptFacts)
    return town.facts


def _new_lamps(town: TownAsked) -> int:
    """The empty cairns: as many as `fill_in` leaves lit, less those that stand."""
    marks = town.catalogue.cards[CardId(FILL_IN)].marks
    cairns = sum(to.value for mark in marks for state, to in mark.sets.items()
                 if state in STRETCHES and isinstance(to, SetTo) and isinstance(to.value, int))
    return cairns - standing(_facts(town))


def _lodge_stones_total(town: TownAsked) -> Fraction:
    bound = town.at.town.economy.tallies.get(BOUND, 0)
    return Fraction(sum(price(town.at.town, bound + lamp) for lamp in range(_new_lamps(town))))


def _lodge_share_new(town: TownAsked) -> Fraction:
    return amount(town.at.town.plan.catalogue.effects[LODGE_SHARE]) * _new_lamps(town)


def _beacon_share_total(town: TownAsked) -> Fraction:
    """In percent, for the lamps that rate counts now, whether or not the beacon is picked yet."""
    now = town.at.town
    each, second = now.plan.catalogue.effects[BEACON_SHARE], now.plan.catalogue.effects[SECOND_WORKING]
    return amount(each) * number_for(now, each) + (amount(second) if acts(now, second) else 0)


def _last_lamp_filled(town: TownAsked) -> str:
    """Numbered from the gate, and the furthest two are the ones that go without (EN129). Where the lamps have names the
    line leaves the article to this one."""
    last = standing(_facts(town)) - FAR_PAIR
    if last <= 0:
        raise NoNumber("no lamp is filled")
    named = _facts(town).value((Fact.STATE, "lamps_called")) == "maud"
    return lamp_said(town, last) if named else SAID["ordinal"](Fraction(last))


def _lamps_back(off: str) -> Callable[[TownAsked], Answer]:
    """What the orders would give back if that were what came off, said before they are answered."""
    def back(town: TownAsked) -> Fraction:
        told = _facts(town).supposing({(Fact.STATE, "o_orders"): "set", (Fact.STATE, "night_off"): off})
        lamps = told.value((Fact.STATE, "night_back"))
        assert isinstance(lamps, int)
        return Fraction(lamps)
    return back


LAMPS: Mapping[str, Callable[[TownAsked], Answer]] = {
    **DARK,
    "lodge_stones_total": _lodge_stones_total, "lodge_share_new": _lodge_share_new,
    "beacon_share_total": _beacon_share_total,
    "last_lamp_filled": _last_lamp_filled,
    "lamps_back_beds": _lamps_back("beds"), "lamps_back_stones": _lamps_back("stones"), "lamps_back_working": _lamps_back("first"),
}
