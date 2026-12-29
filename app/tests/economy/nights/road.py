"""A town with the road to the post open and its second raid told (ii-5), and its dawns one by one."""
from collections.abc import Mapping, Set
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import PlaceId
from ashfall_app.economy.nights.raids import ROAD
from ashfall_app.economy.nights.road import LINE_LEFT, OVER
from ashfall_app.economy.plan import POST_FUEL
from ashfall_app.economy.state import Economy, Load
from ashfall_app.economy.steps import Dawn, dawn
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.units import units
from tests.economy.towns import facts_of

DAY = 86_400
ROAD_TOWN: Mapping[Name, Value] = {(Fact.OPENED, "ii-5"): True, (Fact.SEEN, "raid_2"): True, (Fact.STATE, "season"): "drift"}
CLEAR: Mapping[Name, Value] = {(Fact.STATE, "season"): "clear"}
STILL: Mapping[Name, Value] = {(Fact.STATE, "season"): "still"}
LONE_7: Mapping[Name, Value] = {(Fact.SEEN, "B23"): True, (Fact.SEEN, "count_1"): True}
NO_LINE: Mapping[Name, Value] = {(Fact.SEEN, "raid_2"): False}
EVERY = frozenset(range(99))


def aboard(economy: Economy, load: int) -> Economy:
    """A cart of fuel for the post with this much on it, out on the road."""
    cart = Load(PlaceId("post"), POST_FUEL, units(load), economy.time, economy.time + DAY)
    return replace(economy, loads=(cart,))


def dawns(made: Catalogue, economy: Economy, count: int, more: Mapping[Name, Value] | None = None, seen: Set[int] = EVERY,
          first: Set[int] = frozenset(), paid: Set[int] = frozenset(), new: bool = False,
          cart: int | None = None) -> list[Economy]:
    """The town at each of the next dawns with nothing else going on. Those in `seen` are within a week of a visit, and those in `first`
    are before the season's tenth day. The bill is taken at those in `paid`. The period that the line's raids began in is over, but for a
    `new` line. With `cart`, one with that much fuel on it is out before each of them."""
    out, facts = list[Economy](), facts_of(made, {**ROAD_TOWN, **(more or {})})
    if not new:
        economy = replace(economy, tallies={LINE_LEFT: OVER, **economy.tallies})
    for n in range(count):
        time = economy.time + DAY
        if cart is not None:
            economy = aboard(economy, cart)
        stores = {s: put(seg.start_value, time) for s, seg in economy.stores.items()}
        due = frozenset(what for what, on in ((Dawn.SEEN_WEEK, n in seen), (Dawn.FIRST_DAYS, n in first), (Dawn.WEEK, n in paid)) if on)
        economy = dawn(replace(economy, time=time, stores=stores), made, facts, due, 1).economy
        out.append(economy)
    return out


def raids_on(economies: list[Economy]) -> list[int]:
    """The dawns a raid came on, counting the first as 0: those that find less owed than the dawn before."""
    owed = [e.raids.due_part.get(ROAD, 0) for e in economies]
    return [n for n in range(1, len(owed)) if owed[n] < owed[n - 1]]
