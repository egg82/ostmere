"""The `game:` names of the road's lamps."""
from collections.abc import Callable, Mapping
from fractions import Fraction

from ...design.cards import SetTo
from ...design.facts import KeptFacts
from ...design.ids import EffectId, StateId
from ...design.saying.sums import Answer, NoNumber
from ...design.saying.words import SAID
from ...engine.core.ids import CardId
from ..hands.claims import number_for
from ..nights.bound import price
from ..nights.counted import BOUND, STRETCHES
from ..settling.counts import BEACON_SHARE, FAR_PAIR, FILL_IN, standing
from ..stores import acts
from .asked import TownAsked, amount

SECOND_WORKING = EffectId("iv-7/r_beacon_second")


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


def _beacon_share_total(town: TownAsked) -> Fraction:
    """In percent, for the lamps that rate counts now, whether or not the beacon is picked yet."""
    now = town.at.town
    each, second = now.plan.catalogue.effects[BEACON_SHARE], now.plan.catalogue.effects[SECOND_WORKING]
    return amount(each) * number_for(now, each) + (amount(second) if acts(now, second) else 0)


def _last_lamp_filled(town: TownAsked) -> str:
    """Numbered from the gate, and the furthest two are the ones that go without (EN129)."""
    last = standing(_facts(town)) - FAR_PAIR
    if last <= 0:
        raise NoNumber("no lamp is filled")
    return SAID["ordinal"](Fraction(last))


LAMPS: Mapping[str, Callable[[TownAsked], Answer]] = {
    "lodge_stones_total": _lodge_stones_total, "beacon_share_total": _beacon_share_total,
    "last_lamp_filled": _last_lamp_filled,
}
