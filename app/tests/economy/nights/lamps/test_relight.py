"""A far pair that went dark is lit again as any lamp is (EN129): at a dusk that finds three nights of the whole road in the store,
with nobody walking out to it."""
from ashfall_app.design.catalogue import Catalogue
from tests.economy.nights.lamps.test_far_pair import ROAD, north, whole
from tests.economy.nights.lamps.test_lamps_after import far, stocked
from tests.economy.small import Played, begun, went
from tests.economy.test_dusk import dark, next_dawn

ROADS = 36
"""Three nights of the six lamps on this road, two lamp-nights each."""


def gone_dark(made: Catalogue) -> Played:
    loop = went(north(made, 0), 13)
    assert far(loop) == "dark" and "oil_low" in dark(loop)
    return loop


def dusk_with(loop: Played, oil: int) -> Played:
    """The next dusk, with so many lamp-nights put in the store that morning."""
    morning = next_dawn(went(loop, 11))
    made = loop.plan.catalogue
    return went(begun(stocked(morning.economy, oil), made, ROAD), 13)


def test_a_dark_pair_stays_dark_under_three_nights_of_the_road(made: Catalogue) -> None:
    loop = dusk_with(gone_dark(made), int(whole(made)))
    assert int(whole(made)) < ROADS and far(loop) == "dark" and "oil_low" in dark(loop)


def test_a_dark_pair_is_lit_by_three_nights_of_the_road_with_no_walk(made: Catalogue) -> None:
    loop = dusk_with(gone_dark(made), 200)
    assert far(loop) == "lit" and "oil_low" not in dark(loop) and not loop.economy.claims
