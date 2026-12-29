"""The wear in a ground, as a piece of its own that lies on the ground laid without it."""
from __future__ import annotations

from PIL import Image, ImageChops

from grounds import build, lay
from draw import kit


def over(size: lay.Size, recipe: lay.Recipe) -> Image.Image:
    """The shapes a recipe marks `worn`, clear everywhere else: laid on the ground without them it is the ground with them,
    so what stands in the ground still stands in front of a path."""
    fresh, trodden = (lay.lay(size, recipe, worn=worn).convert("RGB") for worn in (False, True))
    apart = ImageChops.difference(fresh, trodden).split()
    where = kit.point(ImageChops.lighter(ImageChops.lighter(apart[0], apart[1]), apart[2]), lambda v: 255 if v else 0)
    out = Image.new("RGBA", size)
    out.paste(trodden, (0, 0), where)
    return out


def paths(picture: str) -> Image.Image:
    return over(build.sizes()[picture], build.recipes()[picture])
