"""Day fifty-three's drawn things: the causeway's start at the scene's edge, laid out over the slurry of the flats' edge a
stretch at a time, the poles along that edge, the lights low on the far hill, and the wasp in the dry room's lit window.
The causeway's stone is the castle sheet's cobbles in the seam stone's grey, the wasp the animals sheet's bee shrunk to a
thumb's length and dulled, written out so the light pass reads no sheet. Drawn are the slurry and the bare poles, which no sheet has, and the lights, a single grain at
that distance as the lift head's are.

Story spoilers (content/team/week-eight/week-eight.md, Art): never shown to the owner."""
from __future__ import annotations

import math

from PIL import Image, ImageDraw, ImageFilter

from day_forty_five.dayfortyfive_drawn import WINDOW_AT
from day_one.dayone_world import blank_mask, soft
from day_thirty_six.daythirtysix_poses import COLUMN
from draw import kit
from draw.place import H, W, canvas, put

SLURRY = ((0, 362), (28, 368), (52, 386), (66, 412), (62, 448), (0, 448))
"""The flats' edge, where the grey slurry starts: a wedge in the scene's bottom-left corner, clear of everyone."""
WET, SHEEN, DEEP = (104, 106, 108), (156, 158, 160), (74, 74, 76)
START, END = (64, 422), (-8, 390)
"""The causeway's line (scene pixels): from the slurry's edge out over it and off the scene's edge."""
WIDTH = 14
CASTLE = "TimeFantasy_TILES_6.24.17/TILESETS/castle.png"
COBBLES = (144, 16, 192, 48)
"""The castle sheet's cobbled paving (1x)."""
SEAM_STONE = kit.Grade(sat=0.1, mul=(1.0, 1.0, 1.0), bright=0.72, contrast=1.7)
"""Its pale blue-grey taken to the seam stone's darker grey, the joints pulled out so the blocks read."""
RUBBLE = (70, 70, 74)
POLES = ((22, 366), (42, 377), (56, 394), (66, 444))
"""The poles' feet along the slurry's edge, either side of where the causeway leaves it."""
POLE_H, POLE_LIT, POLE_DARK = 16, (128, 98, 70), (78, 58, 42)
LIGHTS = ((-34, 3), (-30, 2), (-27, 3))
"""The far hill's lights (art half grain, from the column's foot): a few low points well left of the lift head's lamps,
so the two never read as one."""
LIGHT, HALO = (255, 196, 120), (220, 120, 54)
WASP = (".abc.", ".def.", "ghijk")
"""The animals sheet's side-on bee shrunk to a thumb's length (5 by 3) and dulled to a paper wasp's amber, written out
pixel by pixel from that cut, as the dry room's window glass is: the lights are drawn without the sheets."""
WASP_KEY = {"a": (53, 62, 61, 255), "b": (123, 117, 96, 255), "c": (119, 115, 93, 255), "d": (53, 55, 50, 255),
            "e": (115, 124, 113, 255), "f": (94, 98, 86, 255), "g": (85, 73, 33, 255), "h": (123, 107, 42, 255),
            "i": (67, 61, 39, 255), "j": (49, 36, 23, 255), "k": (47, 31, 21, 255)}
WASP_AT = (WINDOW_AT[0] + 10, WINDOW_AT[1] + 11)
"""On the lower left pane."""


def slurry() -> Image.Image:
    """The wet grey slurry at half grain, a darker wet margin at its edge and a few pale sheens across it."""
    m, d = blank_mask()
    d.polygon([(x / 2, y / 2) for x, y in SLURRY], fill=255)
    out = soft(m, 0.6, (255,), DEEP)
    inner, di = blank_mask()
    di.polygon([(x / 2, y / 2) for x, y in SLURRY], fill=255)
    out.alpha_composite(soft(inner.filter(ImageFilter.MinFilter(3)), 0.4, (255,), WET))
    d2 = ImageDraw.Draw(out)
    for k, (x, y) in enumerate(((8, 400), (18, 424), (6, 438), (30, 410))):
        d2.line((x, y, x + 10 + k * 2, y), fill=(*SHEEN, 160), width=2)
    return out


def _band(f: float) -> Image.Image:
    """A mask of the causeway from its start to fraction `f` of its length, `WIDTH` wide, square-ended."""
    mask = Image.new("L", (W, H))
    ex, ey = START[0] + f * (END[0] - START[0]), START[1] + f * (END[1] - START[1])
    ang = math.atan2(ey - START[1], ex - START[0]) + math.pi / 2
    ox, oy = math.cos(ang) * WIDTH / 2, math.sin(ang) * WIDTH / 2
    ImageDraw.Draw(mask).polygon([(START[0] + ox, START[1] + oy), (ex + ox, ey + oy), (ex - ox, ey - oy),
                                  (START[0] - ox, START[1] - oy)], fill=255)
    return mask


def causeway(f: float) -> Image.Image:
    """The slurry and the causeway laid over it to fraction `f`: cobbles inside, a rim of rubble round them."""
    out = slurry()
    tile = kit.grade(kit.up(kit.load(CASTLE).crop(COBBLES)), **SEAM_STONE)
    stone = Image.new("RGBA", (W, H))
    for y in range(0, H, tile.height):
        for x in range(0, W, tile.width):
            stone.alpha_composite(tile, (x, y))
    band = _band(f)
    rim = Image.new("RGBA", (W, H), (*RUBBLE, 255))
    rim.putalpha(band.filter(ImageFilter.MaxFilter(5)))
    out.alpha_composite(rim)
    stone.putalpha(band)
    out.alpha_composite(stone)
    return out


def poles() -> Image.Image:
    """Bare poles driven upright along the slurry's edge, so nobody walks into it in the dark: two pixels wide, lit on
    the left, a shade darker at the cut top."""
    out = canvas()
    d = ImageDraw.Draw(out)
    for x, y in POLES:
        d.rectangle((x - 1, y - POLE_H, x - 1, y), fill=(*POLE_LIT, 255))
        d.rectangle((x, y - POLE_H, x, y), fill=(*POLE_DARK, 255))
        d.rectangle((x - 1, y - POLE_H, x, y - POLE_H + 1), fill=(*POLE_DARK, 255))
    return out


def far_lights() -> Image.Image:
    """A few warm points low on the far hill, each in a faint halo, for a screen blend."""
    half = Image.new("RGBA", (W // 2, H // 2))
    halo = Image.new("L", half.size)
    d = ImageDraw.Draw(halo)
    x0, y0, _ = COLUMN
    for dx, dy in LIGHTS:
        d.ellipse((x0 + dx - 3, y0 + dy - 2, x0 + dx + 3, y0 + dy + 2), fill=70)
    glow = Image.new("RGBA", half.size, (*HALO, 255))
    glow.putalpha(halo.filter(ImageFilter.GaussianBlur(1.5)))
    half.alpha_composite(glow)
    for dx, dy in LIGHTS:
        half.putpixel((x0 + dx, y0 + dy), (*LIGHT, 255))
    return kit.up(half)


def wasp() -> Image.Image:
    """The wasp on the window's lower pane, as small as it is beside the glass."""
    out = canvas()
    put(out, kit.pixels(list(WASP), WASP_KEY), *WASP_AT)
    return out
