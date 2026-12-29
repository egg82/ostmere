"""The raids of a paid period that have a place of their own, whatever the worths say: the bend's and the camp's (EN160)."""
from dataclasses import replace

from ...design.conditions import Fact
from ...design.ids import PlaceId
from ..limits.raiders import is_bend, is_camp
from ..state import Economy
from ..stores import Town, acts, stands
from .guards import turned_by_line

BEND, CAMP = PlaceId("road_bend"), PlaceId("camp")
COME = "raids:come"
"""A tally: the raids that have fallen due in this paid period, wherever they went."""
AT_BEND = "raids:bend"
"""A tally, there once the bend has had its raid of this paid period."""


def bound(town: Town) -> PlaceId | None:
    """Which of the two the next raid goes to. The bend has the first of a period, and the camp the first that the bend has not. One that
    starts to count later in a period waits for the next."""
    come, tallies = town.economy.tallies.get(COME, 0), town.economy.tallies
    if not come and _at_bend(town):
        return BEND
    return CAMP if come == (AT_BEND in tallies) and any(is_camp(r) and acts(town, r) for r in town.plan.raiding) else None


def come(town: Town, place: PlaceId | None) -> Economy:
    """One more has fallen due, and this is what `bound` said of it."""
    tallies = {**town.economy.tallies, COME: town.economy.tallies.get(COME, 0) + 1}
    return replace(town.economy, tallies={**tallies, AT_BEND: 1} if place == BEND else tallies)


def _at_bend(town: Town) -> bool:
    """The line's guard takes the rule over only while it turns some away, used up or not. `acts` would let lamps with the poles cut do it too."""
    return (bool(town.facts.value((Fact.STATE, "city_open"))) and any(is_bend(r) and stands(town, r) for r in town.plan.raiding)
            and not turned_by_line(town))
