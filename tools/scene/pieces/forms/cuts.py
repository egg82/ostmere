"""What a recipe takes from the packs beside the parts its row names, each as a step (`_name`) the recipe starts from."""
from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import partial

from PIL import Image

from draw import kit
from pieces.recipe import States

Box = tuple[int, int, int, int]
INSIDE = "TimeFantasy_TILES_6.24.17/TILESETS/inside.png"
FIRES = "hometown_TFcolor_update_8.24/_tfrecolor_8.24/1X/characters/!fires.png"
ASHLANDS = "tf_ashlands/1x/tf_B_ashlands_1.png"
FARM, ICONS = "tf_farmandfort/ff_master_tile_sheet.png", "tf_farmandfort/IconSet/tf_icon_16.png"
CUTS: dict[str, dict[str, tuple[str, Box]]] = {
    "cellar": {"_plank": (FARM, (514, 276, 558, 291)), "_seat": (INSIDE, (418, 501, 430, 512))},
    "mushrooms": {"_one": (ICONS, (192, 240, 208, 256)), "_tuft": (ICONS, (208, 240, 224, 256)),
                  "_flame": (FIRES, (16, 14, 32, 30))},
    "seed_cloth": {"_sheet_of": (FARM, (355, 577, 398, 608)), "_tied": (ICONS, (208, 192, 224, 208))},
    "thorn": {"_shoot": (ASHLANDS, (132, 0, 141, 16)), "_tall": (ASHLANDS, (148, 0, 156, 16)),
              "_two": (ASHLANDS, (210, 0, 224, 16)), "_curl": (ASHLANDS, (128, 32, 158, 48)),
              "_arch": (ASHLANDS, (161, 32, 192, 48))},
}
"""Left, top, right and bottom on the sheet."""


def _cut(piece: str, _: Sequence[Image.Image]) -> States:
    return {name: kit.load(sheet).crop(box) for name, (sheet, box) in CUTS[piece].items()}


ALL: dict[str, Callable[[Sequence[Image.Image]], States]] = {piece: partial(_cut, piece) for piece in CUTS}
