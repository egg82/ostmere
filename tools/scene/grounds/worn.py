"""The wear in a ground, as a piece of its own that lies on the ground laid without it."""
from __future__ import annotations

from PIL import Image, ImageChops

from grounds import build, lay
from draw import kit


def over(size: lay.Size, recipe: lay.Recipe) -> Image.Image:
    """The shapes a recipe marks `worn`, clear everywhere else: laid on the ground without them it is the ground with them,
    so what stands in the ground still stands in front of a path."""
    return _changed(lay.lay(size, recipe), lay.lay(size, recipe, worn=True))


def _changed(under: Image.Image, upper: Image.Image) -> Image.Image:
    """The pixels of `upper` that `under` hasn't, clear everywhere else."""
    apart = ImageChops.difference(under.convert("RGB"), upper.convert("RGB")).split()
    where = kit.point(ImageChops.lighter(ImageChops.lighter(apart[0], apart[1]), apart[2]), lambda v: 255 if v else 0)
    out = Image.new("RGBA", under.size)
    out.paste(upper.convert("RGB"), (0, 0), where)
    return out


def paths(picture: str) -> Image.Image:
    return over(build.sizes()[picture], build.recipes()[picture])


def felled(picture: str, thing: str) -> Image.Image:
    """The ground as it is once every `thing` of its own is gone, to lie where they stood."""
    size, recipe = build.sizes()[picture], build.recipes()[picture]
    rest = {name: at for name, at in recipe["things"].items() if name != thing}
    return _changed(lay.lay(size, recipe), lay.lay(size, {**recipe, "things": rest}))
