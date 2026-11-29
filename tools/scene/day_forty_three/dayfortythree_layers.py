"""Day forty-three's layers (app/ashfall_app/rules/days/week_seven/day_forty_three.toml), in the groups build.py splices
into its draw order: the Still's fog over the camp and the far hill's steam pressed flat under it (`horizon:lid`), both
from W1 (`still_three`). The Still's grade is in frame/grades.py; the lamp line, the gallery and what lies past it are
off the scene (each card's `no_site`), so nothing else here is new. The fog is week four's (D-278); the lid is drawn the
way day thirty-six's column is, since the kit has no steam.

Story spoilers (content/team/week-seven/week-seven.md, Art): never shown to the owner."""
from __future__ import annotations

import random

from PIL import Image

from day_four import dayfour_world as world4
from day_one.dayone_world import FOG, blank_mask, soft
from day_thirty_six.daythirtysix_poses import COLUMN
from frame.output import Layer

STILL_THREE = "feature:still_three"
"""W1, the Still's third turn. Week eight's turn adds the `until` that ends the fog and the lid."""
LID = (-34, 30, 7, 4)
"""The flattened steam at the art's half grain, from the column's foot: it rises this far, then spreads left and right
to these offsets as a thin sheet this many rows deep, lying along the far crest."""


def steam_lid() -> Image.Image:
    """A short stub of steam that climbs a few rows out of the haze and spreads into a flat, thin sheet over the crest."""
    m, d = blank_mask()
    rng = random.Random(43)
    x0, base, _ = COLUMN
    left, right, rise, deep = LID
    top = base - rise
    for k in range(5):
        y = base - k * rise / 4
        r = 1.3 + k * 0.3
        d.ellipse((x0 - r, y - r, x0 + r, y + r), fill=200 - 20 * k)
    for k in range(18):
        t = k / 17
        x = x0 + left + t * (right - left) + rng.uniform(-1, 1)
        fade = 1 - abs(x - x0) / max(-left, right)
        rx, ry = 6 + rng.uniform(0, 3), deep / 2 + rng.uniform(-0.4, 0.4)
        d.ellipse((x - rx, top - ry, x + rx, top + ry), fill=max(0, round(20 + 150 * fade)))
    return soft(m, 0.9, (36, 72, 116, 160), FOG)


def world_layers(walls: Image.Image) -> list[Layer]:
    """The lid lies on the far crest with the backdrop; the fog is an overlay, drawn over everything (audits/depth.py)."""
    return [Layer(id="horizon_lid", img=steam_lid(), when=STILL_THREE),
            Layer(id="fog_still_3", img=world4.fog(1, walls), when=STILL_THREE)]
