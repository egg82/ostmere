"""Pieces that are a stretch of ground, laid as the grounds are: the packs' own tiles, with the packs' own edges."""
from __future__ import annotations

from collections.abc import Sequence

from PIL import Image, ImageChops

from draw import kit
from grounds import build, lay
from pieces.ops import halve
from pieces.recipe import States

Tuft = tuple[int, int, int, int]
SEASONS = "fourseasons_terrain/fourseasons_terrain/tiles_fourseasons/tileB_outside_fall.png"
CLUMP, SPRIG, BLADES = (226, 63, 26, 16), (227, 81, 13, 11), (242, 39, 13, 15)
"""Long grass on that sheet: a wide clump, a small one and a tall one."""


def _ground(size: lay.Size, shapes: Sequence[lay.Shape]) -> Image.Image:
    """Shapes of a ground (grounds/materials.toml) on nothing, at the packs' 1x; `size` is the scene's."""
    img = Image.new("RGBA", size)
    for i, s in enumerate(shapes):
        lay.put(img, s, lay.SEED + i)
    return halve(img)


def _melt() -> Image.Image:
    """Long grass where the frost has gone, in a rim of bare wet earth."""
    img = _ground((424, 128), [
        {"of": "earth", "area": [(10, 66), (34, 34), (88, 22), (156, 18), (222, 10), (298, 18), (358, 20), (404, 42), (414, 72), (398, 100),
                                 (330, 108), (258, 116), (184, 110), (116, 114), (56, 104), (22, 88)]},
        {"of": "sward", "area": [(26, 64), (54, 44), (106, 34), (164, 30), (226, 24), (292, 30), (350, 34), (388, 50), (398, 72), (382, 90),
                                 (322, 96), (254, 104), (184, 98), (118, 102), (66, 92), (36, 80)]}])
    return _tufted(img, ((CLUMP, ((42, 6), (118, 4), (92, 33), (156, 31))), (BLADES, ((76, 4), (166, 8), (26, 30), (126, 34))),
                         (SPRIG, ((62, 14), (102, 10), (146, 9), (184, 26), (58, 37)))))


def _tufted(img: Image.Image, tufts: Sequence[tuple[Tuft, Sequence[tuple[int, int]]]]) -> Image.Image:
    """Long grass set on it, in the colours of `sward`."""
    sheet, g = kit.load(SEASONS), lay.materials()["sward"]["grade"]
    for (x, y, w, h), spots in tufts:
        tuft = kit.grade(sheet.crop((x, y, x + w, y + h)), g["sat"], tuple(g["mul"]), g["bright"], g["contrast"])
        for at in spots:
            img.alpha_composite(tuft, at)
    return img


def crop_strip(_: Sequence[Image.Image]) -> States:
    """A small melt: long grass, and the same place eaten down to the stubble."""
    bank = [(4, 30), (8, 16), (24, 8), (48, 8), (62, 16), (66, 32), (64, 50), (54, 62), (30, 64), (10, 54)]
    grass = [(6, 32), (10, 18), (26, 11), (47, 11), (60, 18), (64, 32), (61, 48), (52, 58), (30, 60), (12, 50)]
    eaten = [(12, 32), (18, 24), (30, 18), (46, 18), (54, 26), (58, 34), (56, 44), (48, 52), (32, 54), (18, 46)]
    green, cut = (_ground((72, 72), [{"of": "earth", "area": bank}, inner]) for inner in ({"of": "sward", "area": grass}, {"of": "stubble", "area": eaten}))
    return {"green": _tufted(green, ((SPRIG, ((2, 2), (20, 22))), (BLADES, ((19, 0),)))), "cut": cut}


def bog(_: Sequence[Image.Image]) -> States:
    """The wet in its bank; the recipe sets the reeds on it."""
    return {"_wet": _ground((192, 88), [
        {"of": "earth", "area": [(10, 48), (24, 32), (54, 20), (96, 12), (146, 12), (174, 24), (182, 46), (170, 66), (132, 76), (76, 78), (32, 70)]},
        {"of": "bog_water", "area": [(22, 48), (36, 36), (64, 28), (98, 20), (142, 20), (164, 30), (172, 46), (160, 62), (126, 70), (76, 72), (38, 64)]}])}


def night_road(_: Sequence[Image.Image]) -> States:
    """The road of the ground `road`, pixel for pixel where that lies and no rock stands over it, as the stars show it."""
    size, recipe = build.sizes()["road"], build.recipes()["road"]
    road = _ground(size, [s for s in recipe["shapes"] if s["of"] == "track"])
    apart = ImageChops.difference(road.convert("RGB"), halve(lay.lay(size, recipe)).convert("RGB")).convert("L")
    road.paste((0, 0, 0, 0), (0, 0), kit.point(apart, lambda v: 255 if v else 0))
    return {"road": _starlit(road)}


def _starlit(way: Image.Image) -> Image.Image:
    return kit.grade(way, 0.35, (0.94, 1.0, 1.14), 1.6, 0.9)


def pole_bridge(_: Sequence[Image.Image]) -> States:
    """The way over the bog: what two more arms change in the road of the ground `road`, so that they leave it without a seam."""
    size, recipe = build.sizes()["road"], build.recipes()["road"]
    road = next(s for s in recipe["shapes"] if s["of"] == "track")
    ends: list[lay.Shape] = [{"line": [[66, 222], [92, 240], [116, 248]], "wide": 34}, {"line": [[262, 248], [300, 248], [344, 242]], "wide": 34}]
    was, way = _ground(size, [road]), _ground(size, [road | {"arms": [*road["arms"], *ends]}])
    same = kit.point(ImageChops.difference(was.convert("RGB"), way.convert("RGB")).convert("L"), lambda v: 0 if v else 255)
    way.paste((0, 0, 0, 0), (0, 0), ImageChops.darker(same, was.getchannel("A")))
    return {"_way": way, "_pale_way": _starlit(way)}


def stone_rooms(_: Sequence[Image.Image]) -> States:
    """The stone of the walls of the ground `hill_house`, and the floor of the room under it."""
    return {"_face": _ground((124, 48), [{"of": "masonry", "box": [0, -24, 124, 44], "built": True}]),
            "_flags": _ground((124, 84), [{"of": "hearthstone", "box": [0, 0, 124, 84], "built": True}])}


def melt() -> States:
    return {"green": _melt()}
