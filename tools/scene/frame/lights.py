"""The chapters' own lights (fires, glows, lit windows), in draw order: build.py lays them over everything, between the
camp fire's and the ridge's light, as one group."""
from __future__ import annotations

from day_eight import dayeight_layers as d8
from day_fifty_three import dayfiftythree_layers as d53
from day_eleven import dayeleven_layers as d11
from day_forty_five import dayfortyfive_layers as d45
from day_four import dayfour_layers as d4
from day_thirty import daythirty_layers as d30
from day_thirty_nine import daythirtynine_layers as d39
from day_thirty_seven import daythirtyseven_layers as d37
from day_thirty_three import daythirtythree_layers as d33
from day_three import daythree_layers as d3
from day_twelve import daytwelve_layers as d12
from day_two import daytwo_layers as d2
from frame.output import Layer


def day_lights() -> list[Layer]:
    return [
        *d2.light_layers(),
        *d3.light_layers(),
        *d4.light_layers(),
        *d8.light_layers(),
        *d11.light_layers(),
        *d12.light_layers(),
        *d30.light_layers(),
        *d33.light_layers(),
        *d37.light_layers(),
        *d39.light_layers(),
        *d45.light_layers(),
        *d53.light_layers(),
    ]
