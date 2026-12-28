"""The opening's things for pieces/today.py, each with the grade that today's build bakes into its layer."""
from __future__ import annotations

import random

from PIL import Image

from day_one import dayone
from day_two import daytwo
from draw import kit
from draw import parts
from draw.kit import T
from draw.place import canvas, put
from draw.tints import WOOD
from frame.output import Layer, bake


def baked(name: str, img: Image.Image) -> Image.Image:
    return bake(Layer(id=name, img=img, when="always"))


def cleared() -> Image.Image:
    return baked("cleared", parts.cleared(random.Random(7)))


def ring() -> Image.Image:
    return baked("ring", parts.at_fire(parts.campfire_split("camp_campfire_unlit")[0]))


def camp_fire(lit: int) -> Image.Image:
    out = ring()
    out.alpha_composite(_wood(lit))
    return out


def flames() -> Image.Image:
    return _wood(1)


def _wood(lit: int) -> Image.Image:
    _, top = parts.campfire_split("camp_campfire_lit" if lit else "camp_campfire_unlit")
    return baked("fire_lit" if lit else "fire_laid", parts.at_fire(top))


def fireback() -> Image.Image:
    return baked("fireback", parts.fireback())


def lean_to() -> Image.Image:
    return baked("lean_to", dayone.lean_to())


def larder() -> Image.Image:
    return baked("larder", dayone.larder(WOOD))


def smoke_rack() -> Image.Image:
    return baked("smoke_rack", dayone.smoke_rack())


def shelter() -> Image.Image:
    """The windbreak as i-0 has it: a hide hung on the pole frame."""
    return baked("n1_shelter", daytwo.n1_shelter(daytwo.hide_frame()))


def stump() -> Image.Image:
    """A sawn stump by the fire, i-0's seat."""
    img = canvas()
    put(img, kit.curated("camp_stump_a"), parts.FIRE[0] + 1.85 * T, parts.FIRE[1] + 0.25 * T)
    return img


def woodstack() -> Image.Image:
    return baked("woodstack", daytwo.woodstack())


def stones() -> Image.Image:
    return baked("stones_1", parts.stones_heap(0))
