"""Day thirty-nine's made things: the forge where the pipe comes up at the trench's end, its coals once B29 lights it and
their glow, and the stool's iron foot. The forge is the hometown kit's stone hearth with its stack (its mouth the pit the
pipe's heat comes up into) and the kit's anvil beside it; the coals are drawn in the kit's stove-coal colours, since the
kit has no lit outdoor hearth, and the glow is drawn as the fire's light is.

Story spoilers (content/team/week-six/week-six.md, Art): never shown to the owner."""
from __future__ import annotations

import random

from PIL import Image

from day_thirty_eight.daythirtyeight_made import PIPE_END
from draw import kit
from draw.parts import stool
from draw.place import canvas, put

INSIDE = "hometown_TFcolor_update_8.24/_tfrecolor_8.24/1X/tilesets/tileB_inside.png"
HEARTH = (136, 217, 170, 247)
"""The stone hearth and the foot of its stack on the indoor sheet (1x pixels)."""
STACK = (10, 22, 6)
"""The stack's left and right edges and its foot (hearth-box pixels): above the foot only the stack is the hearth's."""
MOUTH = (7, 19, 24, 27)
"""The hearth's dark mouth (hearth-box pixels): the pit."""
ANVIL = (200, 208, 228, 225)
FOOT = (PIPE_END[0], PIPE_END[1] + 14)
"""The hearth's foot, a little below the pipe's end, so the glass runs in under its back."""
ANVIL_AT = (FOOT[0] - 42, FOOT[1] + 2)
EMBER, COAL, HOT = (251, 96, 34), (172, 44, 30), (255, 196, 92)
"""The kit stove's coal colours: its orange bar, its dark red and its brightest pips."""
GLOW = (164, 74, 22)


def _hearth() -> Image.Image:
    box = kit.load(INSIDE).crop(HEARTH)
    left, right, foot = STACK
    for y in range(foot):
        for x in range(box.width):
            if not left <= x < right:
                box.putpixel((x, y), (0, 0, 0, 0))
    return box


def _anvil() -> Image.Image:
    a = kit.load(INSIDE).crop(ANVIL)
    box = a.getchannel("A").getbbox()
    assert box is not None
    return a.crop(box)


def _at_foot(sprite: Image.Image, feet: tuple[float, float]) -> tuple[float, float]:
    return feet[0] - sprite.width / 2, feet[1] - sprite.height


def pit() -> Image.Image:
    """The forge cold: the hearth over the pipe's end, its mouth dark, and the anvil to its left."""
    hearth, anvil = kit.up(_hearth()), kit.up(_anvil())
    out = canvas()
    put(out, anvil, *_at_foot(anvil, ANVIL_AT))
    put(out, hearth, *_at_foot(hearth, FOOT))
    return out


def coals() -> Image.Image:
    """A bed of coals heaped on the mouth's floor: dark red thinning upward into the dark, an orange row along the
    floor, and a scatter of bright pips."""
    hearth = _hearth()
    x0, y0 = _at_foot(kit.up(hearth), FOOT)
    left, top, right, bottom = MOUTH
    half = Image.new("RGBA", hearth.size)
    rng = random.Random(39)
    for y in range(top + 2, bottom):
        full = (y - top - 1) / (bottom - top - 1)
        for x in range(left + 1, right - 1):
            if y == bottom - 1:
                half.putpixel((x, y), (*EMBER, 255))
            elif rng.random() < full:
                half.putpixel((x, y), (*COAL, 255))
    for _ in range(7):
        half.putpixel((rng.randrange(left + 2, right - 2), rng.randrange(bottom - 4, bottom - 1)), (*HOT, 255))
    out = canvas()
    put(out, kit.up(half), x0, y0)
    return out


def glow(strength: float) -> Image.Image:
    """The forge's light on the yard round it, for a screen blend, smaller than the camp fire's."""
    centre = (FOOT[0], FOOT[1] - 12)
    light = Image.new("RGBA", canvas().size, (*GLOW, 255))
    light.putalpha(kit.radial(light.size, centre, 3.0 * kit.T, int(255 * strength), 0, squash=0.75))
    return light


IRON = (70, 72, 78)
IRON_EDGE = (40, 41, 46)


def iron_stool() -> Image.Image:
    """The stool with an iron foot under its short leg, filling what the leg is short by."""
    out = stool()
    box = out.getchannel("A").getbbox()
    assert box is not None
    x0, _, _, y1 = box
    for x in range(x0, x0 + 8):
        out.putpixel((x, y1 - 1), (*IRON_EDGE, 255))
        out.putpixel((x, y1 - 2), (*IRON, 255))
        out.putpixel((x, y1 - 3), (*IRON, 255))
        out.putpixel((x, y1 - 4), (*IRON, 255))
    return out
