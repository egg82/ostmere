"""The hearth for pieces/today.py, as today's build lays its layers: each with its grade, the later over the earlier."""
from __future__ import annotations

from PIL import Image, ImageChops

from day_one.dayone_pieces import baked
from day_three import daythree_fire as fire
from draw.place import canvas
from pieces.forms import camp

FIRE_FOOT = (272, 249)
"""Where `opened_fire` stands inside today's walls. The piece's own foot puts both down where that fire burned before them."""


def _opened(state: str) -> Image.Image:
    left, _, right, bottom = camp.camp_fire("lit").getbbox() or (0, 0, 0, 0)
    out = canvas()
    out.alpha_composite(camp.camp_fire(state), (FIRE_FOOT[0] - (left + right) // 2, FIRE_FOOT[1] - bottom))
    return out


def ring() -> Image.Image:
    """The fire's stones and the wood laid in them."""
    return _opened("laid")


def flames() -> Image.Image:
    return _opened("flames")


def hearth(stages: int) -> Image.Image:
    """All the courses so far round the opening's fire: its stones lie under them, its wood stands inside."""
    return _built(stages, flames())


def cold(stages: int) -> Image.Image:
    """The same while its fire is out: its wood laid, and nothing alight."""
    return _built(stages)


def _built(stages: int, *within: Image.Image) -> Image.Image:
    out = ring()
    for img in (*(baked("clay_hearth", far) for far, _ in _courses(stages)), *within, *_before(stages)):
        out.alpha_composite(img)
    return out


def flames_in(stages: int) -> Image.Image:
    """What the near wall and the pot leave to be seen of the fire, for the pass that night doesn't dim."""
    out = flames()
    for img in _before(stages):
        out.putalpha(ImageChops.subtract(out.getchannel("A"), img.getchannel("A")))
    return out


def _courses(stages: int) -> list[tuple[Image.Image, Image.Image]]:
    return [fire.hearth(n) for n in range(1, stages + 1)]


def _before(stages: int) -> list[Image.Image]:
    return [*(baked("clay_hearth", near) for _, near in _courses(stages)), baked("stew_pot", fire.pot())]
