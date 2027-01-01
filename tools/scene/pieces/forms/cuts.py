"""What a recipe takes from the packs beside the parts its row names, each as a step (`_name`) the recipe starts from."""
from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import partial

from PIL import Image

from draw import kit
from pieces.forms.drawn import loop, plume
from pieces.recipe import States

Box = tuple[int, int, int, int]
INSIDE = "TimeFantasy_TILES_6.24.17/TILESETS/inside.png"
FIRES = "hometown_TFcolor_update_8.24/_tfrecolor_8.24/1X/characters/!fires.png"
ASHLANDS = "tf_ashlands/1x/tf_B_ashlands_1.png"
CAVES = "cavesandmines_TFcolor_update_8.24/_tfrecolor_8.24/master_cavesmines.png"
FALL = "fourseasons_terrain/fourseasons_terrain/tiles_fourseasons/tileB_outside_fall.png"
DOORS = "elements_castlecatacomb_4.6.25/recolor_timefantasy/RPGMAKER/1X/characters/!doors_cc.png"
OUTSIDE = "TimeFantasy_TILES_6.24.17/TILESETS/outside.png"
FARM, ICONS = "tf_farmandfort/ff_master_tile_sheet.png", "tf_farmandfort/IconSet/tf_icon_16.png"
CUTS: dict[str, dict[str, tuple[str, Box]]] = {
    "cellar": {"_plank": (FARM, (514, 276, 558, 291)), "_seat": (INSIDE, (418, 501, 430, 512)),
               "_steps_left": (CAVES, (502, 422, 517, 448)), "_steps_right": (CAVES, (523, 422, 538, 448))},
    "mushrooms": {"_one": (ICONS, (192, 240, 208, 256)), "_tuft": (ICONS, (208, 240, 224, 256)),
                  "_flame": (FIRES, (16, 14, 32, 30))},
    "stone_and_iron_doors": {"_ajar": (DOORS, (96, 64, 112, 96)), "_wide": (DOORS, (96, 96, 112, 128))},
    "stone_house": {"_logs": (OUTSIDE, (178, 49, 192, 65))},
    "seed_cloth": {"_sheet_of": (FARM, (355, 577, 398, 608)), "_tied": (ICONS, (208, 192, 224, 208))},
    "warm_stream": {"_tall": (FALL, (224, 32, 240, 61)), "_tuft": (FALL, (240, 36, 256, 54)), "_tufts": (FALL, (224, 64, 252, 78)),
                    "_stone": (ASHLANDS, (0, 32, 16, 48)), "_stonelet": (ASHLANDS, (16, 32, 32, 48)),
                    "_stones": (ASHLANDS, (48, 32, 64, 48))},
    "thorn": {"_shoot": (ASHLANDS, (132, 0, 141, 16)), "_tall": (ASHLANDS, (148, 0, 156, 16)),
              "_two": (ASHLANDS, (210, 0, 224, 16)), "_curl": (ASHLANDS, (128, 32, 158, 48)),
              "_arch": (ASHLANDS, (161, 32, 192, 48))},
}
"""Left, top, right and bottom on the sheet."""


def _cut(piece: str, _: Sequence[Image.Image]) -> States:
    return {name: kit.load(sheet).crop(box) for name, (sheet, box) in CUTS[piece].items()}


def _warm_stream(parts: Sequence[Image.Image]) -> States:
    """Its cuts, and the steam off the water as steps for the recipe to set over the bank."""
    steam = loop("hill", plume(14, 44, "white", (1.2, 4), 12, 200, 1.5, 2, 4))
    return _cut("warm_stream", parts) | {f"_{n}": img for n, img in steam.items()}


ALL: dict[str, Callable[[Sequence[Image.Image]], States]] = {piece: partial(_cut, piece) for piece in CUTS} | {"warm_stream": _warm_stream}
