"""One person's walking sheet as a figure, on the square every pose is drawn on."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from PIL import Image

from pieces.dress import FACINGS, cell
from pieces.ops import flip
from pieces.palette import INKS

SIDE = 72
FEET = (36, 56)
def square() -> Image.Image:
    return Image.new("RGBA", (SIDE, SIDE))


def shadow(img: Image.Image, wide: int) -> None:
    dark = Image.new("RGBA", (wide, 4), (*INKS["outline"], 255))
    dark.paste((0, 0, 0, 0), (0, 0, 2, 1))
    dark.paste((0, 0, 0, 0), (wide - 2, 0, wide, 1))
    dark.paste((0, 0, 0, 0), (0, 3, 2, 4))
    dark.paste((0, 0, 0, 0), (wide - 2, 3, wide, 4))
    img.alpha_composite(dark, (FEET[0] - wide // 2, FEET[1] - 4))


@dataclass(frozen=True)
class Figure:
    sheet: Image.Image
    worn: Mapping[str, Image.Image] = field(default_factory=dict[str, Image.Image])
    foot_out: bool = False
    marked: bool = False
    """What is worn and held is drawn as its mark (recipe.py)."""

    @property
    def child(self) -> bool:
        return self.sheet.width < 60

    def frame(self, facing: str, step: int = 1, loaded: bool = False) -> Image.Image:
        """One cell with what is carried, on a square, the feet at FEET."""
        w, h = cell(self.sheet)
        y, out, body = FACINGS.index(facing) * h, square(), square()
        body.paste(self.sheet.crop((step * w, y, step * w + w, y + h)), (FEET[0] - w // 2, FEET[1] - h))
        bob = 0 if step == 1 else 1
        for layer in ("under", "behind", "body", "over", "load") if loaded else ("behind", "body", "over"):
            img = body if layer == "body" else self._carried(layer, facing)
            if img is not None:
                out.alpha_composite(img if layer == "body" else moved(img, 0, bob))
        return out

    def _carried(self, layer: str, facing: str) -> Image.Image | None:
        """What is worn or carried on this side, on a square as the body is."""
        w, h = cell(self.sheet)
        img, turned = self.worn.get(f"_{layer}_{facing}"), False
        if img is None and facing == "right":
            img, turned = self.worn.get(f"_{layer}_left"), True
        if img is None:
            return None
        out = square()
        out.alpha_composite(img, (FEET[0] - w // 2, FEET[1] - h))
        return moved(flip(out), -1, 0) if turned else out


def only_rows(img: Image.Image, top: int, bottom: int) -> Image.Image:
    """Only these rows, counted up from the feet: from `top` above them down to `bottom`."""
    out = square()
    box = (0, FEET[1] - top, SIDE, FEET[1] - bottom)
    out.paste(img.crop(box), box[:2])
    return out


def moved(img: Image.Image, dx: int, dy: int) -> Image.Image:
    out = square()
    out.paste(img, (dx, dy))
    return out
