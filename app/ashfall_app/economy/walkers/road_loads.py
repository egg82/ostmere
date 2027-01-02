"""The loads of a stretch of the lamp road: how many there are, and how many the party has room for (iv-7's gaps.txt, gap 60)."""
import math
from fractions import Fraction

from ...design.cards import Card
from ...design.catalogue import Catalogue
from ...design.effects import CardTarget, CrewTarget, Do, Effect, Measured, On, StoreTarget
from ...design.ids import CrewId
from ...design.sets import applied
from ...design.until_change.same import Same
from ...engine.core.ids import StoreId
from ..nights.counted import STRETCHES
from ..shares import NONE, WHOLE
from ..state import Trip
from ..stores import Town, acts

LOADS = StoreTarget(StoreId("carry_loads"))
UNPLACED = Measured("game:loads_unplaced")
LAMP, FOUR, SLED, SETTER = Measured("game:stretch_lamps"), Measured("game:four_road_loads"), Measured("game:sleds"), CrewTarget(CrewId("setters"))
_RATES = Same[tuple[Effect, ...]]()


def rates(catalogue: Catalogue) -> tuple[Effect, ...]:
    return _RATES.of(catalogue, lambda: tuple(
        e for e in catalogue.effects.values() if LOADS in e.reaches and e.each in ((LAMP,), (FOUR,), (SLED,), (SETTER,))))


def on_stretch(town: Town, card: Card) -> Fraction:
    """What the setters have to carry, as the card is set now."""
    return max(NONE, _each(town, card, On.NEED, LAMP) * _lamps(town, card))


def room(town: Town, card: Card, setters: int) -> Fraction:
    """What so many of them and their one sled carry, less their food."""
    carried = _each(town, card, On.CAP, SETTER) * setters + _each(town, card, On.CAP, SLED)
    return carried * (WHOLE - _each(town, card, On.NEED, FOUR) / 4)


def size(trip: Trip) -> int:
    return len((*trip.people, *trip.along))


def unplaced(town: Town, card: Card, trip: Trip | None) -> Fraction:
    """A part of a load over is a load over. None while nobody would go."""
    return Fraction(max(0, math.ceil(on_stretch(town, card) - room(town, card, size(trip))))) if trip else NONE


def _each(town: Town, card: Card, on: On, each: Measured | CrewTarget) -> Fraction:
    """What the rates that count by this come to for one of it."""
    total = NONE
    for effect in rates(town.plan.catalogue):
        here = not effect.within or CardTarget(card.id) in effect.within
        if effect.on is on and effect.each == (each,) and here and acts(town, effect):
            assert isinstance(effect.amount, Fraction)
            total += -effect.amount if effect.op is Do.TAKE else effect.amount
    return total


def _lamps(town: Town, card: Card) -> int:
    """What the card's own marks set the lamps of its stretch to as it ends."""
    found = (n for mark in card.marks if town.facts.holds(mark.when) for state, n in applied(mark.sets, lambda _: None).items() if state in STRETCHES)
    return int(next(found, 0) or 0)
