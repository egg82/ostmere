"""Day fifty-two's dig by the ruin's stone (`dig_hall`), a few paces out from the slab the player woke on: a scrape at its
first stage, a pit shored with stakes once a floor of charred boards shows in its far wall (V10), deeper with a second
floor under the first (V12), and cut back into steps, floor under floor, at B36; the ladder Lucy's job lashes stands in
it. The spoil is Farm and Fort's soil mounds, the shoring its spear shaft cut short, the ladder the dungeon sheet's cut
narrow. Drawn are the pit, its earth walls and the boards' edges in them, which no sheet has at this size.

Story spoilers (content/team/week-eight/week-eight.md, "The dig"): never shown to the owner."""
from __future__ import annotations

from PIL import Image, ImageDraw

from day_four.dayfour_made import FARM, MOUNDS
from day_three.daythree_poses import staff
from day_two.daytwo import cut
from draw import kit
from draw.place import H, W, canvas, put
from draw.tints import SOIL, WOOD

DIG = (40, 196)
"""The pit's far lip at its middle (scene pixels): open ground below the hall's foot, a few paces out from the slab."""
SIZES = ((16, 6), (24, 9), (28, 11), (30, 12))
"""Each state's opening at the art's half grain, width and height: the scrape, shored, deeper, stepped."""
DEPTHS = (0.35, 0.5, 0.6, 0.6)
"""How much of each state's opening is the far wall's face rather than the dark below it."""
STEPS = 3
"""How many floors the stepped pit is cut back into."""
FACE, FACE_LIT, DARK, RIM, BOARD, SEAM = ((104, 84, 68), (132, 110, 90), (24, 20, 20), (150, 140, 128), (58, 38, 28),
                                          (92, 64, 44))
DUNGEON = "TimeFantasy_TILES_6.24.17/TILESETS/dungeon.png"
LADDER = (381, 69, 403, 82)
"""Three rungs of the dungeon sheet's ladder (1x)."""
RAIL = 4
LADDER_WOOD = kit.Grade(sat=0.3, mul=(1.04, 1.0, 0.9), bright=0.85, contrast=1.0)
"""The sheet's dark purple rails taken to plain wood, duller than the camp's new timber: stakes lashed in a hurry."""
"""Columns of each rail kept when the ladder is cut narrow."""


def _box(w: int, h: int, inset: int = 0) -> tuple[int, int, int, int]:
    x, y = DIG[0] // 2, DIG[1] // 2
    return x - w // 2 + inset, y + inset // 2, x + w // 2 - inset, y + h - inset // 2


def _hole(d: ImageDraw.ImageDraw, w: int, h: int, depth: float, inset: int = 0) -> None:
    """One oval opening: the far wall's lit face above, the dark below, a pale lip of ash round the near edge (an
    inset step's lip is its own earth, lit)."""
    x0, y0, x1, y1 = _box(w, h, inset)
    d.ellipse((x0, y0, x1, y1), fill=(*(FACE_LIT if inset else RIM), 255))
    d.ellipse((x0 + 1, y0, x1 - 1, y1 - 1), fill=(*DARK, 255))
    face = y0 + round((y1 - y0) * depth)
    d.chord((x0 + 1, y0, x1 - 1, y0 + 2 * (face - y0)), 180, 360, fill=(*FACE, 255))
    d.arc((x0 + 1, y0, x1 - 1, y1 - 1), 200, 340, fill=(*FACE_LIT, 255))


def _floor(d: ImageDraw.ImageDraw, w: int, h: int, row: int) -> None:
    """A floor's charred boards seen edge-on in the far wall, `row` half-grain rows below the lip."""
    x0, y0, x1, _ = _box(w, h)
    y = y0 + row
    span = (x1 - x0) * 2 // 3
    for x in range((x0 + x1) // 2 - span // 2, (x0 + x1) // 2 + span // 2):
        d.point((x, y), fill=(*(SEAM if x % 4 == 0 else BOARD), 255))


def _pit(stage: int) -> Image.Image:
    small = Image.new("RGBA", (W // 2, H // 2))
    d = ImageDraw.Draw(small)
    w, h = SIZES[stage - 1]
    if stage < 4:
        _hole(d, w, h, DEPTHS[stage - 1])
        for k in range(stage - 1):
            _floor(d, w, h, 2 + k * 2)
    else:
        for k in range(STEPS):
            _hole(d, w, h, DEPTHS[3], inset=k * 4)
            _floor(d, w - k * 8, h, 2 + k * 2)
    return kit.up(small)


def _stakes(w: int) -> Image.Image:
    """Three short shores standing along the far lip."""
    stake = kit.grade(staff(), **WOOD)
    stake = stake.crop((0, 0, stake.width, 10))
    out = canvas()
    for f in (0.2, 0.5, 0.8):
        put(out, stake, DIG[0] - w + f * w * 2 - stake.width / 2, DIG[1] - 7)
    return out


def _spoil(n: int) -> Image.Image:
    """`n` soil mounds heaped at the pit's near right, below the larder: the dark earth from under the ash."""
    out = canvas()
    for i, box in enumerate(MOUNDS[:n]):
        m = kit.grade(cut(FARM, box), **SOIL)
        put(out, m, DIG[0] + 24 + (i % 2) * 10, DIG[1] - m.height + 30 - (i // 2) * 6)
    return out


def dig(stage: int) -> Image.Image:
    """The dig in state `stage`: 1 the scrape, 2 shored with a floor in its wall, 3 the second floor under the first,
    4 stepped."""
    out = _pit(stage)
    if stage >= 2:
        out.alpha_composite(_stakes(SIZES[stage - 1][0]))
    out.alpha_composite(_spoil(min(stage + 1, 3)))
    return out


def ladder() -> Image.Image:
    """The ladder lashed for the dig, cut narrow, standing on the pit's floor with its top over the far lip."""
    src = kit.load(DUNGEON).crop(LADDER)
    narrow = Image.new("RGBA", (RAIL * 2, src.height))
    narrow.alpha_composite(src.crop((0, 0, RAIL, src.height)))
    narrow.alpha_composite(src.crop((src.width - RAIL, 0, src.width, src.height)), (RAIL, 0))
    out = canvas()
    put(out, kit.grade(kit.up(narrow), **LADDER_WOOD), DIG[0] - 16, DIG[1] - 6)
    return out
