"""Which rates say anything about raids: how often one comes, where it goes, what stops it and what it takes."""
from fractions import Fraction

from ...design.effects import Do, Effect, Flow, Measured, On, Per, PlaceTarget
from ...design.ids import PlaceId
from .kinds import NO_STORE
from .later import town_stores

LINE, LARDER = PlaceTarget(PlaceId("game:line")), PlaceTarget(PlaceId("game:larder"))


def on_the_town(e: Effect) -> bool:
    """The nights from one raid to the next (TIME), and what one takes of the town's stores (NEED)."""
    return Flow.RAIDS in e.each and (e.on is On.TIME and e.unit == "nights" or e.on is On.NEED and bool(town_stores(e)) and not set(town_stores(e)) & NO_STORE)


def counts_raids(e: Effect) -> bool:
    """Raids a season on the road as a whole, and the lone wolves' part of them. Those of a place further on, and what turns some of
    the road's away beside its two guards, are item S1's still."""
    if e.on is not On.RAIDS or e.per is not Per.SEASON or e.reaches != (Flow.RAIDS,) or e.each:
        return False
    return e.within == (Flow.LONE_WOLVES,) or e.op in (Do.SET, Do.ADD) and e.within in ((), (LINE,)) and isinstance(e.amount, Fraction)


def is_guard(e: Effect) -> bool:
    """How many each guarded place turns away in a season."""
    return e.on is On.RAIDS and e.each == (Measured("game:guarded_places"),)


def is_worth(e: Effect) -> bool:
    return e.on is On.WORTH and e.op is Do.SET and e.within in ((LINE,), (LARDER,))


def is_stop(e: Effect) -> bool:
    """That none goes somewhere. It is done by what it takes over, the worths of that place."""
    return e.on is On.RAIDS and e.op is Do.SET and e.amount == 0 and bool(e.takes_over)


def is_most(e: Effect) -> bool:
    """The loads that a raid on the road takes at most, and the share of the larder that it can reach."""
    return e.on is On.CAP and e.reaches == (Flow.RAIDS,) and e.op is Do.SET and (e.unit == "loads" and not e.within or e.unit == "fraction" and e.within == (LARDER,))
