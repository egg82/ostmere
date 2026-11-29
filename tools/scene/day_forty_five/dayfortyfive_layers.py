"""Day forty-five's layers (app/ashfall_app/rules/days/week_seven/day_forty_five.toml), in the groups build.py splices into
its draw order: the dry room's lit window at the hall's west end once P8's last stage is laid (week-seven.md, Art: "the
scriptorium's lit window at the hall's end", player-made, warm). The rest of the week's art is its own item.

Story spoilers (content/team/week-seven/week-seven.md, Art): never shown to the owner."""
from __future__ import annotations

from PIL import Image, ImageDraw, ImageFilter

from draw.place import canvas
from frame.output import Layer

STAGES = 10
ROOM_DONE = f"pushes:scriptorium@{STAGES}"
"""P8's last stage: the dry room at the hall's west end is roofed, its window lit."""
WINDOW = (652, 186)
"""The hall's west end wall, left of the hall's own lit windows (cast/people_layers.py, HALL_GLOW)."""


def _window() -> Image.Image:
    """One warm window, softened, smaller than the hall's own."""
    img = canvas()
    d = ImageDraw.Draw(img)
    x, y = WINDOW
    d.ellipse((x - 14, y - 7, x + 14, y + 7), fill=(255, 176, 84, 150))
    d.ellipse((x - 5, y - 3, x + 5, y + 3), fill=(255, 222, 150, 230))
    return img.filter(ImageFilter.GaussianBlur(4))


def light_layers() -> list[Layer]:
    return [Layer(id="dry_room_lit", img=_window(), when=ROOM_DONE, blend="screen", ungraded=True)]
