"""The hearth for pieces/today.py, as today's build lays its layers: each with its grade, the later over the earlier."""
from __future__ import annotations

from PIL import Image

from day_one.dayone_pieces import baked, flames, ring
from day_three import daythree_fire as fire


def hearth(stages: int) -> Image.Image:
    """All the courses so far round the opening's fire: its stones lie under them, its wood stands inside."""
    far, near = zip(*(fire.hearth(n) for n in range(1, stages + 1)))
    out = ring()
    for img in (*(baked("clay_hearth", f) for f in far), flames(), *(baked("clay_hearth", n) for n in near), baked("stew_pot", fire.pot())):
        out.alpha_composite(img)
    return out
