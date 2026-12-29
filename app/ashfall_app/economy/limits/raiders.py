"""Which rates say anything about raids: how often one comes, where it goes, what stops it and what it takes."""
from fractions import Fraction

from ...design.effects import CardTarget, Do, Effect, Flow, Measured, On, Per, PlaceTarget
from ...design.ids import PlaceId
from ...engine.core.ids import CardId
from .kinds import NO_STORE
from .later import town_stores

LINE, LARDER, FLATS, YARD = (PlaceTarget(PlaceId(name)) for name in ("game:line", "game:larder", "game:flats_road", "town"))
POST = PlaceTarget(PlaceId("post"))
BEND, CAMP = PlaceTarget(PlaceId("game:road_bend")), CardTarget(CardId("camp"))


def on_the_town(e: Effect) -> bool:
    """The nights from one raid to the next (TIME), and what one takes of the town's stores (NEED)."""
    return Flow.RAIDS in e.each and (e.on is On.TIME and e.unit == "nights" or e.on is On.NEED and bool(town_stores(e)) and not set(town_stores(e)) & NO_STORE)


def counts_raids(e: Effect) -> bool:
    """Raids a season on the road as a whole, and the lone wolves' part of them. One off the flats' counts once raids
    are for every leg (iv-4/r_line_season). Those of the other places further on are item S1's still."""
    if e.on is not On.RAIDS or e.per is not Per.SEASON or e.reaches != (Flow.RAIDS,) or e.each:
        return False
    return e.within == (Flow.LONE_WOLVES,) or e.op in (Do.SET, Do.ADD) and e.within in ((), (LINE,), (FLATS,)) and isinstance(e.amount, Fraction)


def is_guard(e: Effect) -> bool:
    """How many each guarded place turns away in a season."""
    return e.on is On.RAIDS and e.each == (Measured("game:guarded_places"),)


def is_pins(e: Effect) -> bool:
    """How many the pins turn away in a season, on the one leg that they are on."""
    return e.on is On.RAIDS and e.op is Do.TAKE and e.per is Per.SEASON and len(e.each) == 1 and isinstance(e.each[0], CardTarget) and isinstance(e.amount, Fraction)


def is_line_unread(e: Effect) -> bool:
    """While it acts nobody reads the line, so a raid is seen only after it lands."""
    return e.on is On.TIME and e.scope == "line unread"


def is_line_guard(e: Effect) -> bool:
    """How many the guards of the whole road turn away in a season, wherever they come."""
    return e.on is On.RAIDS and e.op is Do.TAKE and e.per is Per.SEASON and e.reaches == (Flow.RAIDS,) and not e.within and not e.each


def is_bend(e: Effect) -> bool:
    """That the first raid of each paid period goes to the bend."""
    return e.on is On.RAIDS and e.op is Do.SET and e.amount == 1 and e.per is Per.SEASON and e.reaches == (Flow.RAIDS,) and e.within == (BEND,)


def is_camp(e: Effect) -> bool:
    """That one raid of each paid period goes to the camp, and so not on the road."""
    return e.on is On.RAIDS and e.op in (Do.SET, Do.TAKE) and e.amount == 1 and e.per is Per.SEASON and e.reaches == (Flow.RAIDS,) and e.within == (CAMP,)


def is_cart_share(e: Effect) -> bool:
    """The part of a cart's load that one raid takes."""
    return e.on is On.CAP and e.reaches == (Flow.RAIDS,) and e.op is Do.SET and e.unit == "fraction_of_load" and not e.within


def is_cart_room(e: Effect) -> bool:
    """The loads that a cart holds. The great one's are its own, and change no raid (EN160)."""
    return e.on is On.CAP and e.op is Do.SET and e.unit == "loads" and bool(e.reaches) and all(isinstance(t, CardTarget) for t in e.reaches)


def is_worth(e: Effect) -> bool:
    return e.on is On.WORTH and e.op is Do.SET and e.within in ((LINE,), (LARDER,), (YARD,))


def is_worn(e: Effect) -> bool:
    """What each season adds to the worth of a place, or takes off it."""
    return e.on is On.WORTH and e.op is Do.ADD and e.per is Per.SEASON and e.within == (YARD,) and isinstance(e.amount, Fraction)


def is_stop(e: Effect) -> bool:
    """That none goes somewhere. It is done by what it takes over, the worths of that place."""
    return e.on is On.RAIDS and e.op is Do.SET and e.amount == 0 and bool(e.takes_over)


def is_most(e: Effect) -> bool:
    """The loads that a raid on the road takes at most, and the share of the larder that it can reach."""
    return e.on is On.CAP and e.reaches == (Flow.RAIDS,) and e.op is Do.SET and (e.unit == "loads" and not e.within or e.unit == "fraction" and e.within == (LARDER,))


def is_more(e: Effect) -> bool:
    """The loads that a raid on one stretch of the road takes over the most (ii-6/r_house_thin)."""
    return e.on is On.CAP and e.reaches == (Flow.RAIDS,) and e.op is Do.ADD and e.unit == "loads" and len(e.within) == 1


def is_fuel_cart(e: Effect) -> bool:
    """What a raid takes of the fuel on its way to the post. It has left the town's stores and never reaches the post's (EN117)."""
    return e.on is On.STORE and e.op is Do.ADD and e.per is Per.EACH and e.each == (Flow.RAIDS,) and e.within == (POST,) and isinstance(e.amount, Fraction)


def is_gate_count(e: Effect) -> bool:
    """Raids more or fewer on the closed gate in a season."""
    return e.on is On.RAIDS and e.scope == "gate" and e.per is Per.SEASON and e.op in (Do.ADD, Do.TAKE) and isinstance(e.amount, Fraction)


def of_raids(e: Effect) -> bool:
    """Any of these."""
    return any(kind(e) for kind in (on_the_town, counts_raids, is_guard, is_line_guard, is_pins, is_bend, is_camp, is_worth, is_worn, is_stop, is_most, is_more, is_cart_share, is_cart_room, is_fuel_cart, is_gate_count))
