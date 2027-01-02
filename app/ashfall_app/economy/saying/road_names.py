"""The `game:` names of the carts and of the cold post."""
import math
from collections.abc import Callable, Mapping
from fractions import Fraction

from ...design.conditions import Fact
from ...design.cards import ByParty, Card
from ...design.ids import EffectId, PersonId, PlaceId
from ...design.saying.sums import Answer, NoNumber
from ...engine.core.ids import CardId
from ...engine.core.units import QUANTITY_SCALE
from ..cardlife.parties import why_not
from ..cards import goes_now, state_of
from ..nights.counted import CARTS_ROBBED
from ..plan import POST_FUEL
from ..stages import finished
from ..walkers.road_loads import on_stretch, room, size
from .asked import TownAsked, amount

SIXTH = 5
"""Nights from the morning of the news, which follows the first after the hold, to the sixth: iii-5's `sold` waits `days:news>=5`."""


def _nights_to_sixth(town: TownAsked) -> Answer:
    days = town.facts.value((Fact.DAYS, "news"))
    if not isinstance(days, int):
        raise NoNumber("the news hasn't come")
    return Fraction(max(0, SIXTH - days))


def _fuel_carts(town: TownAsked) -> Fraction:
    """Those that have left and not arrived. The loads of a day are kept as one, so they are counted by what one cart carries."""
    economy = town.at.town.economy
    sent = sum(load.amount for load in economy.loads
               if load.place == POST and load.store == POST_FUEL and load.lands_at > economy.time)
    return Fraction(math.ceil(Fraction(sent, QUANTITY_SCALE) / amount(town.catalogue.effects[ONE_CART])))


def _stretch(town: TownAsked) -> Card:
    """The first that isn't done, and the last once they all are."""
    cards = [town.catalogue.cards[name] for name in STRETCH_CARDS]
    return next((c for c in cards if not finished(state_of(town.at.town.economy, c.id), c)), cards[-1])


def _party_room(town: TownAsked) -> Fraction:
    """Of the party that is out or would go, by itself too. While nobody would, of three, or of as many as are free (1302)."""
    card, at = _stretch(town), town.at.town
    if trip := goes_now(at, card):
        return room(at, card, size(trip))
    doer = card.doer
    free = {p for p in (*doer.come, *doer.if_empty) if why_not(at, card, p) is None} if isinstance(doer, ByParty) else set[PersonId]()
    return room(at, card, min(NOBODY_SET, len(free)))


NOBODY_SET = 3
STRETCH_CARDS = CardId("road_1"), CardId("road_2"), CardId("road_3")
POST, ONE_CART = PlaceId("post"), EffectId("iii-5/r_cart_one")
ROAD: Mapping[str, Callable[[TownAsked], Answer]] = {
    "nights_to_sixth": _nights_to_sixth, "fuel_carts_road": _fuel_carts,
    "carts_robbed": lambda town: Fraction(town.at.town.economy.tallies.get(CARTS_ROBBED, 0)),
    "stretch_loads": lambda town: on_stretch(town.at.town, _stretch(town)), "party_loads_less_food": _party_room,
}
