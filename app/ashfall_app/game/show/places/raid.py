"""The next raid on the road to the post and what the guards cost (SC35). The raid is the economy's own forecast."""
from ....design.cards import BillLine
from ....design.conditions import Fact
from ....design.ids import BillId, PlaceId, StateId
from ....economy.bill.prices import ENDED, joined, price
from ....economy.hands.claims import owed_for
from ....economy.limits.raiders import is_line_unread
from ....economy.nights.guards import LINE_GUARD, PINNED
from ....economy.nights.places import LEGS
from ....economy.nights.road import Ahead, ahead
from ....economy.stores import acts
from ...screen import RaidView
from ...work import GuardView
from ..desk import Desk

POST = PlaceId("post")
"""The place whose road is raided."""
FUEL = "fuel"
GUARDS = (*(leg.guard for leg in LEGS if leg.guard), LINE_GUARD)


def forecast(d: Desk, road: PlaceId, stood: tuple[str, ...]) -> RaidView | None:
    """None for a road that no raid comes to now."""
    raid = ahead(d.at.town) if road == POST and not _unread(d) else None
    if raid is None:
        return None
    return RaidView(road, FUEL if raid.fuel else raid.place, tuple(raid.takes.items()), raid.standing, _rows(d, raid), stood, True, raid.turned)


def _unread(d: Desk) -> bool:
    return any(is_line_unread(e) and acts(d.at.town, e) for e in d.catalogue.effects.values())


def _rows(d: Desk, raid: Ahead) -> tuple[GuardView, ...]:
    """Those that are paid for: a guard whose line isn't on the bill yet costs nothing. One that is off has a price for each answer, and
    so none of its own."""
    lines = {b.id: b for b in d.catalogue.bill}
    on = [g for g in GUARDS if d.facts.value((Fact.STATE, g)) not in (None, "none")]
    if raid.pins:
        on.append(StateId(PINNED))
    return tuple(_row(d, line) for g in on if joined(d.at.town, line := lines[BillId(g)]))


def _row(d: Desk, line: BillLine) -> GuardView:
    if d.facts.holds(ENDED):
        return GuardView(StateId(line.id), True, None)
    cost = price(d.at.town, line)
    return GuardView(StateId(line.id), True, tuple(cost.stores.items()), sum(owed_for(d.at.town, e) for e in cost.hours))
