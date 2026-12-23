"""The hearth for pieces/today.py, as today's build lays its layers: each with its grade, the later over the earlier."""
from __future__ import annotations

from PIL import Image, ImageChops

from day_one.dayone_pieces import baked, flames, ring
from day_three import daythree_fire as fire


def hearth(stages: int) -> Image.Image:
    """All the courses so far round the opening's fire: its stones lie under them, its wood stands inside."""
    return _built(stages, flames())


def cold(stages: int) -> Image.Image:
    """The same while its fire is out: no wood alight inside."""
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
