"""Day thirty-six's drawn things: the white column standing over the far hill beyond the crest, and n14 sat at the fire
turned from the hearth tying the fiddle into its cloth, n15 stood at his side to take it. The column is drawn as the
stream's steam is (the kit has no steam), taller and slower, one thin column; the bundle is day twenty-nine's fiddle with
day four's hide over its body; the two are the sheets they are drawn with everywhere else.

Story spoilers (content/team/week-six/week-six.md, Art): never shown to the owner."""
from __future__ import annotations

import math
import random

from PIL import Image

from cast.people_moments import ARRIVALS
from day_four.dayfour_made import hide
from day_one.dayone_world import FOG, blank_mask, soft
from day_twenty_nine.daytwentynine_poses import FIDDLER_AT, fiddle
from day_two.daytwo_poses import person
from draw import kit
from draw.place import canvas

COLUMN = (296, 46, 4)
"""The column's foot (x, y at the art's half grain, just behind the far crest, clear of the hall's chimney smoke) and
its top's y: it stands up out of the haze and thins away above the ridge's trees."""
KEEPER_AT = (FIDDLER_AT[0] - 25, FIDDLER_AT[1] + 15)
"""n15's feet a step down and to n14's left, away from the hearth and clear of the drying rack, facing him."""


def steam_column() -> Image.Image:
    """A thin column of slow puffs, widening and fading as it climbs, leaning a little with height."""
    m, d = blank_mask()
    rng = random.Random(36)
    x0, base, top = COLUMN
    n = 26
    for k in range(n):
        t = k / (n - 1)
        y = base - t * (base - top)
        x = x0 + 1.6 * math.sin(t * 3.1) + t * 3 + rng.uniform(-0.4, 0.4)
        r = 1.3 + t * 2.4
        d.ellipse((x - r, y - r, x + r, y + r), fill=round(200 - 150 * t))
    return soft(m, 0.9, (36, 72, 116, 160), FOG)


def bundle() -> Image.Image:
    """The fiddle laid flat with its cloth wrapped over the body, the neck left out."""
    body = fiddle().rotate(-45, expand=True)
    cloth = kit.resize(hide(), (11, 9))
    out = Image.new("RGBA", body.size)
    out.alpha_composite(body)
    out.alpha_composite(cloth, (body.width - cloth.width - 2, body.height - cloth.height - 2))
    box = out.getchannel("A").getbbox()
    assert box is not None
    return out.crop(box)


def wrapping() -> Image.Image:
    """n14 sat, the bundle in his lap, and n15 stood at his side; one image, so the crowd check sees them as one group."""
    wrapped = bundle()
    out = canvas()
    out.alpha_composite(person(ARRIVALS["n14"], "left", FIDDLER_AT, drop=7,
                               held=[(wrapped, -wrapped.width - 1, -wrapped.height - 6)]))
    out.alpha_composite(person(ARRIVALS["n15"], "right", KEEPER_AT))
    return out
