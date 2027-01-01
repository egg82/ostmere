"""The keepers, the sick fire's ring, the warm beds, and what has no drawing of its own piece's parts to be cut from."""
from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence

from PIL import Image, ImageDraw

from draw import kit
from pieces.forms.drawn import glow, over, painted
from pieces.ops import CLEAR, mul, remap, swap, trim
from pieces.palette import INKS, RAMPS, Rgb
from pieces.recipe import States, drawing

HOODED = ("timefantasy_characters/timefantasy_characters/sheets/chara4.png", (26, 144, 52, 180))
"""The hooded one of the fourth sheet, facing us: a standing figure with no wings."""
RING = ("TimeFantasy_TILES_6.24.17/TILESETS/outside.png", (67, 297, 110, 336))
TALL = 10
"""How many rows longer than a person's the keeper's robe is."""
HEAD = 12
"""The hood's and the face's rows, which the lantern takes the place of."""


def _figure() -> Image.Image:
    sheet, box = HOODED
    img = kit.load(sheet).crop(box)
    img = remap(img, lambda x, y, p: (p[0], p[1], p[2], 255 if p[3] > 200 else 0))
    return swap(trim(img), "any", "stone")


SHAPES_CUT = (("ooo.", "o.o.", "o.o.", "ooo.", "ooo."), (".o..", ".o..", "ooo.", "o.o.", "o.o."), ("oooo", "..o.", ".o..", "o...", "oooo"),
              ("o..o", "o..o", ".oo.", "o..o", "o..o"), (".oo.", "o..o", "o...", "o..o", ".oo."))
"""The five small shapes over the low door, no letters anybody knows."""


def _on_shadow(body: Image.Image) -> Image.Image:
    """The lantern's room at the top, left clear, and under the robe the shadow a person has."""
    out = Image.new("RGBA", (body.width + 2, body.height + 2), CLEAR)
    ImageDraw.Draw(out).ellipse((0, out.height - 5, out.width - 1, out.height - 1), fill=(55, 64, 70, 255), outline=(22, 18, 20, 255))
    out.alpha_composite(body, (1, 0))
    ImageDraw.Draw(out).rectangle((0, 0, out.width - 1, HEAD - 1), fill=CLEAR)
    return out


def _seated(body: Image.Image) -> Image.Image:
    """The legs out of sight, and a hand lying open on each knee."""
    out = _on_shadow(body.crop((0, 0, body.width, body.height - 5)))
    draw = ImageDraw.Draw(out)
    for left in (3, out.width - 7):
        draw.rectangle((left, out.height - 9, left + 3, out.height - 7), fill=(*RAMPS["stone"][3], 255), outline=(*RAMPS["stone"][0], 255))
        draw.point((left + 1, out.height - 8), fill=(*RAMPS["stone"][3], 255))
    return out


def stone_keepers(_: Sequence[Image.Image]) -> States:
    """A headless robe a head and shoulders over a person, and the same sitting. The recipe sets a lantern on each."""
    body = _figure()
    w, h = body.size
    waist = h - 8
    tall = Image.new("RGBA", (w, h + TALL), CLEAR)
    tall.paste(body.crop((0, 0, w, waist)), (0, 0))
    fold = body.crop((0, waist - 1, w, waist))
    for i in range(TALL):
        tall.paste(fold, (0, waist + i))
    tall.paste(body.crop((0, waist, w, h)), (0, waist + TALL))
    return {"_body": _on_shadow(tall), "_seat": _seated(body)}


def sick_fire_ring(_: Sequence[Image.Image]) -> States:
    """One of the pack's ring stones, set close round a charcoal fire, and the coals in it."""
    sheet, box = RING
    img = kit.load(sheet).crop(box)
    stone = trim(img.crop((0, 20, 7, 28)))
    char, hot, rng = RAMPS["char"], RAMPS["ember"], random.Random(5)

    def coal(x: int, y: int) -> tuple[Rgb, int] | None:
        if math.hypot((x - 8.5) / 9, (y - 4.5) / 5) >= 1:
            return None
        roll = rng.random()
        return (hot[2] if roll < 0.08 else hot[1] if roll < 0.22 else char[1 + (roll > 0.6)]), 255
    out = Image.new("RGBA", (30, 22), CLEAR)
    out.alpha_composite(painted(18, 10, coal), (6, 7))
    for x, y in sorted(((15 + 12 * math.cos(a * math.pi / 6), 11 + 7 * math.sin(a * math.pi / 6)) for a in range(12)), key=lambda p: p[1]):
        out.alpha_composite(stone, (max(round(x - stone.width / 2), 0), max(min(round(y - stone.height / 2), 22 - stone.height), 0)))
    soft = glow(30, 20, (hot[2], hot[1]), 90, 0)(0)
    return {"_ring": out, "sick_fire_glow": over((soft, 14, 16), size=(58, 42))}


def warm_bed(_: Sequence[Image.Image]) -> States:
    """A bed of turned earth seen as ii-1's are: two ridges and the furrow between, ragged at both ends."""
    rng = random.Random(8)
    earth, mud = RAMPS["earth"], RAMPS["mud"]

    def dot(x: int, y: int) -> tuple[Rgb, int] | None:
        if not rng.randrange(3) <= x < 22 - rng.randrange(3) or (y in (0, 12) and rng.random() < 0.5):
            return None
        ridge, roll = (2, 3, 2, 1, 0, 0, 2, 3, 2, 1, 0, 0, 0)[y], rng.random()
        tone = mud[1] if ridge == 0 or roll < 0.15 else earth[min(ridge + (roll > 0.85), 3)]
        return tone, 255
    return {"_bed": painted(22, 13, dot)}


def lens_on_its_nail(_: Sequence[Image.Image]) -> States:
    """A short stake stood by the bed, and the lens hung on a nail in it."""
    img = Image.new("RGBA", (12, 17), CLEAR)
    draw = ImageDraw.Draw(img)
    draw.rectangle((1, 1, 4, 16), fill=(*INKS["wood"], 255), outline=(*INKS["outline"], 255))
    draw.rectangle((4, 3, 8, 3), fill=(*INKS["stonedark"], 255))
    draw.line((8, 4, 8, 6), fill=(*INKS["cord"], 255))
    draw.ellipse((5, 6, 11, 12), fill=(*INKS["water"], 255), outline=(*RAMPS["brass"][3], 255))
    draw.point((7, 8), fill=(*INKS["frost"], 255))
    return {"on_nail": img}


def _borrowed(piece: str, *names: str) -> States:
    """Some of another piece's states as the build makes them, for a piece whose own recipe is another lot's. Only states
    that borrow nothing themselves, since a piece they borrow may borrow this one."""
    from pieces import build   # build imports the forms

    row = next(r for r in build.rows() if r["id"] == piece)
    return build.make(row, {piece: {n: build.recipes()[piece][n] for n in names}}, kit.TF, {})


def pot_on_the_post(_: Sequence[Image.Image]) -> States:
    """The town's pot, scrubbed to a dull metal, upside down for the gate's own post, a mark in soot on its bottom."""
    rows = "..ooooo.. .onnnnno. .onsnsno. .onnsnno. .ooooooo. .olnmmmo. .olnmmmo. oolnmmmoo onnnnmmmo ooooooooo"
    return {"pot_gatepost": drawing({"rows": rows, "o": "lead0", "m": "lead1", "n": "lead2", "l": "lead3", "s": "soot"})}


def struck_door(_: Sequence[Image.Image]) -> States:
    """iii-3's low door in the gallery's grey, shut, the row of shapes over it and one line cut through the shapes."""
    door = _borrowed("stone_and_iron_doors", "_rock", "_set", "stone_shut")["stone_shut"]
    door = mul(swap(trim(door), "any", "stone"), 0.72, 0.72, 0.75)
    out = Image.new("RGBA", (door.width, door.height + 10), CLEAR)
    out.alpha_composite(door, (0, 10))
    draw = ImageDraw.Draw(out)
    dark, face, light = ((*RAMPS["stone"][i], 255) for i in (0, 1, 3))
    left = door.width // 2 - 16
    draw.rectangle((left, 0, left + 32, 10), fill=face, outline=dark)
    for i, rows in enumerate(SHAPES_CUT):
        for y, row in enumerate(rows):
            for x, mark in enumerate(row):
                if mark == "o":
                    draw.point((left + 3 + i * 6 + x, 3 + y), fill=dark)
    draw.line((left + 2, 5, left + 30, 5), fill=light)
    draw.line((left + 2, 6, left + 30, 6), fill=dark)
    return {"door_struck": out}


ALL: dict[str, Callable[[Sequence[Image.Image]], States]] = {
    "stone_keepers": stone_keepers, "black_ash": sick_fire_ring, "kates_lens": lens_on_its_nail, "marks": pot_on_the_post, "sacks": struck_door}
