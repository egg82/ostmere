"""Day forty-five's drawn art: the crack from the forge to the palisade and the seam of ash it leaves, the dry room's
lit window, and the three at the hall door with the box. The kit has no crack, steam or ash on the ground, so those
are drawn at the art's half grain the way day forty-three's lid is; the window's glass is the hometown kit's small
window, the box its small chest, and the people its walking sheets.

Story spoilers (content/team/week-seven/week-seven.md, Art): never shown to the owner."""
from __future__ import annotations

import random

from PIL import Image, ImageFilter

from day_eleven.dayeleven_poses import kid
from day_one.dayone_world import blank_mask, soft
from day_two.daytwo_poses import Who, person
from draw import kit
from draw.place import canvas

CRACK: tuple[tuple[int, int], ...] = ((537, 340), (543, 314), (538, 290), (548, 264), (540, 242), (536, 218), (531, 196),
                                      (536, 176), (530, 158), (534, 147))
"""The crack's line, from the foot of the forge's right side up through the open yard to the palisade's foot, between
the pipe's bracket and the watch ring."""
TOWN = "hometown_TFcolor_update_8.24/_tfrecolor_8.24/1X/tilesets/"
WINDOW_GLASS = ("................", "................", "................", "...bbbbbbbbbb...", "...bsssbbssss...",
                "...bsssbbssss...", "...bsssbbssss...", "................", "................", "................")
"""The kit's small window (its frame and four panes) as a 1x map of its panes: `b` is glass, `s` the shine on it. The
lights are drawn without the sheets, as the others are, so the glass is written out here."""
WINDOW_AT = (650, 178)
"""The window's top-left on the hall's west end wall, under the eave, between the figure at the corner and the door."""
CHEST = (TOWN + "tileB_inside.png", (80, 48, 97, 65))
"""The kit's small chest."""
SHEETS = "timefantasy_characters/timefantasy_characters/sheets/"
MONSTERS = "tf_monsters_assetpack/tf_monsters_assetpack/TimeFantasy_Monsters/1x/"
SCRIBES: dict[str, Who] = {"n31": (MONSTERS + "npc5.png", 3), "n32": (MONSTERS + "npc6.png", 2)}
"""A woman in a hooded robe (`n31`) and a grey-bearded man in a dark coat (`n32`)."""
GIRL = 2
"""`n33`: the children's sheet's third child, fair hair in bunches."""
AT_DOOR = {"n31": (674, 242), "n32": (711, 242), "n33": (748, 244)}
"""Their feet before the hall door, a figure's width apart."""


def _line(d_line: list[tuple[float, float]], jag: float, seed: int) -> list[tuple[float, float]]:
    """The crack's points at half grain, three to each leg of the line, each nudged a little so the edge wanders."""
    rng = random.Random(seed)
    pts = [(x0 + t / 3 * (x1 - x0), y0 + t / 3 * (y1 - y0)) for (x0, y0), (x1, y1) in zip(d_line, d_line[1:]) for t in range(3)]
    return [(x / 2 + rng.uniform(-jag, jag), y / 2 + rng.uniform(-jag, jag)) for x, y in [*pts, d_line[-1]]]


def crack() -> Image.Image:
    """The open crack: a dark split in the ground, two pixels wide, with short forks off it."""
    m, d = blank_mask()
    pts = _line(list(CRACK), 0.9, 45)
    d.line(pts, fill=255, width=1)
    rng = random.Random(46)
    for (x, y) in pts[2:-1:3]:
        side = rng.choice((-1, 1))
        d.line((x, y, x + side * rng.uniform(2, 4), y + rng.uniform(-2, 1)), fill=200, width=1)
    return soft(m, 0.3, (60, 140, 230), (24, 18, 16))


def crack_light() -> Image.Image:
    """The crack's heat and steam: a hot line along it, a low glow round it, and steam lifting off it."""
    m, d = blank_mask()
    d.line(_line(list(CRACK), 0.9, 45), fill=255, width=1)
    glow = soft(m, 2.0, (20, 40, 70), (255, 120, 44))
    line = soft(m, 0.2, (200,), (255, 214, 150))
    s, sd = blank_mask()
    rng = random.Random(47)
    for x, y in _line(list(CRACK), 0.9, 45)[:-1:2]:
        for k in range(3):
            r = 1.5 + k
            sd.ellipse((x - r + rng.uniform(-1, 1), y - 3 - 4 * k - r, x + r, y - 3 - 4 * k + r), fill=150 - 40 * k)
    steam = soft(s, 1.4, (30, 60, 90), (196, 198, 204))
    out = canvas()
    for img in (steam, glow, line):
        out.alpha_composite(img)
    return out


def seam() -> Image.Image:
    """The seam of dry ash where the crack closed: a pale, cold grey band along its line, its edge darker where the dry
    meets the wet ground, flecked."""
    pts = _line(list(CRACK), 0.9, 45)
    m, d = blank_mask()
    d.line(pts, fill=255, width=4)
    band = soft(m, 0.4, (140,), (92, 92, 96))
    c, cd = blank_mask()
    cd.line(pts, fill=255, width=2)
    band.alpha_composite(soft(c, 0.3, (230,), (206, 208, 212)))
    f, fd = blank_mask()
    rng = random.Random(48)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        for _ in range(4):
            t = rng.random()
            fd.point((x0 + t * (x1 - x0) + rng.uniform(-1, 1), y0 + t * (y1 - y0)), fill=255)
    flecks = soft(f, 0.1, (200,), (120, 120, 124))
    band.alpha_composite(flecks)
    return band


def window() -> Image.Image:
    """The window's panes alight: the kit window's glass, warm, for a screen blend, the frame and a cross of glazing
    bars left clear so the wall's own wood shows as them; a faint spill of light round it."""
    size = (len(WINDOW_GLASS[0]) * 2, len(WINDOW_GLASS) * 2)
    white, clear = (255, 255, 255, 255), (0, 0, 0, 0)
    blue = kit.up(kit.pixels(list(WINDOW_GLASS), {"b": white, "s": white})).getchannel("A")
    shine = kit.up(kit.pixels(list(WINDOW_GLASS), {"b": clear, "s": white})).getchannel("A")
    glass = Image.new("RGBA", size, (255, 190, 96, 235))
    glass.paste((255, 222, 150, 235), mask=shine)
    glass.putalpha(kit.point(blue, lambda v: 235 if v else 0))
    box = glass.getbbox()
    assert box is not None
    mid_x, mid_y = (box[0] + box[2]) // 2 // 2 * 2, (box[1] + box[3]) // 2 // 2 * 2
    glass.paste((0, 0, 0, 0), (mid_x - 1, box[1], mid_x + 1, box[3]))
    glass.paste((0, 0, 0, 0), (box[0], mid_y - 1, box[2], mid_y + 1))
    out = canvas()
    spill = Image.new("RGBA", (size[0] + 16, size[1] + 16))
    spill.paste((255, 150, 60, 70), (8, 8, 8 + size[0], 8 + size[1]))
    out.alpha_composite(spill.filter(ImageFilter.GaussianBlur(4)), (WINDOW_AT[0] - 8, WINDOW_AT[1] - 8))
    out.alpha_composite(glass, WINDOW_AT)
    return out


def chest() -> Image.Image:
    """The box, wrapped: the kit's chest at one and a half times its size, drained and darkened toward oilcloth."""
    sheet, box = CHEST
    piece = kit.load(sheet).crop(box)
    piece = kit.resize(piece, (piece.width * 3 // 2, piece.height * 3 // 2))
    return kit.grade(piece, sat=0.3, mul=(0.92, 0.98, 0.9), bright=1.1, contrast=1.1)


def scribe(who: str) -> Image.Image:
    """One of the two grown ones at the hall door; the man has the box in his arms."""
    at = AT_DOOR[who]
    if who == "n32":
        box = chest()
        return person(SCRIBES[who], "down", at, held=[(box, -box.width / 2, -box.height - 6)])
    return person(SCRIBES[who], "down", at)


def girl() -> Image.Image:
    return kid(GIRL, "down", AT_DOOR["n33"])
