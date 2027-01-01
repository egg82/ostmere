"""An animal's other frames on the sheet its row's box is cut from."""
from __future__ import annotations

from collections.abc import Sequence

from PIL import Image

from draw import kit
from pieces.forms.laid import melt
from pieces.forms.lying import trampled
from pieces.ops import swap
from pieces.recipe import States

MONSTERS = "tf_monsters_assetpack/tf_monsters_assetpack/TimeFantasy_Monsters/1x"


def deer_and_elk(_: Sequence[Image.Image]) -> States:
    """The elk's walk: the three frames of the row its standing frame is the middle of; the melt the deer stand on, and the ash they have trampled."""
    sheet = kit.load(f"{MONSTERS}/monster_elk.png")
    return {f"elk_walk_{i + 1}": swap(sheet.crop((65 * i, 66, 65 * i + 65, 132)), "yellow+brown+red", "deer") for i in range(3)} | melt() | {
        "_bed_1": trampled(58, 23, "trodden", 13, 8), "_bed_2": trampled(58, 23, "trodden", 14, 8), "_deep": trampled(44, 15, "dark", 18, 8),
        "_churn": trampled(150, 48, "walked", 15, 10), "_torn": trampled(110, 30, "dark", 16, 10)}
