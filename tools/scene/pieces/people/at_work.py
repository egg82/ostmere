"""The player at a job or with nothing in hand, each state today's own drawing of it (cast/player_layers.py and the modules it takes from), cut so
that the feet are at the middle of the bottom edge, as a person's picture is placed. A prop that reaches under
the feet lifts the figure by as much."""
from __future__ import annotations

from collections.abc import Callable
from functools import cache

from PIL import Image

from cast.player_layers import player_layers
from day_one import dayone_poses
from day_two import daytwo_poses
from draw.place import BY_FIRE, GAP, LIE, RUBBLE, SEAT, WALL_REST

Feet = tuple[float, float]
CLEARING = (282.0, 246.0)
"""cast/sited_work.py's `clearing_a_spot`."""

LAYERS: dict[str, tuple[str, Feet]] = {
    "first_lying": ("figure_lying", LIE),
    "on_arm": ("figure_arm", LIE),
    "on_knees": ("figure_knees", LIE),
    "stood_up": ("figure_up", (LIE[0], LIE[1] + 2)),
    "by_fire": ("figure_by_fire", BY_FIRE),
    "on_stool": ("figure_on_stool", SEAT),
    "by_fire_stool_away": ("figure_by_fire_stool_away", SEAT),
    "carrying": ("figure_gathering", GAP),
    "picking": ("figure_scavenging", RUBBLE),
    "against_wall": ("figure_resting", WALL_REST),
    "kneeling_work": ("figure_clearing_a_spot", CLEARING),
    "knapping": ("figure_knapping", BY_FIRE),
    "knapping_seated": ("figure_knapping_seated", SEAT),
    "roasting": ("figure_roasting", BY_FIRE),
    "roasting_seated": ("figure_roasting_seated", SEAT),
    "reading": ("figure_reading", BY_FIRE),
    "reading_seated": ("figure_reading_seated", SEAT),
    "sitting_up": ("figure_sitting_up", SEAT),
    "sitting_up_low": ("figure_by_fire", BY_FIRE),
    "looking_out": ("figure_looking_out", dayone_poses.LOOKOUT),
    "building": ("figure_building_lean_to", dayone_poses.WORK["lean_to"]),
}
"""Each state's layer in today's scene, and where its feet are there."""
OTHERS: dict[str, tuple[Callable[[], Image.Image], Feet]] = {
    "snaring": (dayone_poses.snaring, (424.0, 246.4)),
    "giving": (daytwo_poses.giving_stool, daytwo_poses.GIVING),
}


@cache
def _todays() -> dict[str, Image.Image]:
    return {layer["id"]: layer["img"] for layer in player_layers()}


def drawn(state: str) -> Image.Image:
    if state in OTHERS:
        make, (x, y) = OTHERS[state]
        img = make()
    else:
        name, (x, y) = LAYERS[state]
        img = _todays()[name]
    box = img.getchannel("A").getbbox()
    assert box is not None
    half = max(int(x) - box[0], box[2] - int(x))
    return img.crop((int(x) - half, box[1], int(x) + half, max(int(y), box[3])))
