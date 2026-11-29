"""Day forty-five's layers (app/ashfall_app/rules/days/week_seven/day_forty_five.toml), in the groups build.py splices into
its draw order: the three at the hall door with the box from W8 (`door:box`, a window on `hold_clock`, B31's clock, until
W9); the crack from the forge to the palisade from W10 until B32 closes it, then the seam of dry ash it leaves (a ground
layer, cold grey); the dry room's lit window from B33, once P8's last stage is laid. W10's night is in frame/grades.py.
W9 and SL49 are lines; the held heat, the pages and the shelf are at the forge and the hall as they stand (each card's
`site`).

Story spoilers (content/team/week-seven/week-seven.md, Art): never shown to the owner."""
from __future__ import annotations

from day_forty_five import dayfortyfive_drawn as drawn
from frame.output import Layer

STAGES = 10
ROOM_DONE = f"pushes:scriptorium@{STAGES}&feature:script_read"
"""P8's last stage laid, and B33 (day_forty_six.toml, after A52 at P8's finish): the dry room's lamp lit."""
AT_DOOR = "feature:books_came&store:hold_clock@4..12"
"""W8 (`hold_clock` 4, hours since B31) until W9 at 12: the three at the hall door with the box."""
CRACK_OPEN = "feature:floor_hot&store:hold_clock@20"
"""W10, at `hold_clock` 20 once W9: the crack opens. B32 (`seam_held`) closes it."""
HELD = "feature:seam_held"
"""B32: the crack held shut, a seam of dry ash where it ran, from then on."""


def ground_layers() -> list[Layer]:
    return [Layer(id="yard_seam", img=drawn.seam(), when=HELD),
            Layer(id="yard_crack", img=drawn.crack(), when=CRACK_OPEN, until=HELD)]


def figure_layers() -> list[Layer]:
    return [Layer(id="figure_n31_at_the_hall_door", img=drawn.scribe("n31"), when=AT_DOOR),
            Layer(id="figure_n32_at_the_hall_door", img=drawn.scribe("n32"), when=AT_DOOR),
            Layer(id="figure_n33_at_the_hall_door", img=drawn.girl(), when=AT_DOOR)]


def light_layers() -> list[Layer]:
    return [Layer(id="dry_room_lit", img=drawn.window(), when=ROOM_DONE, blend="screen", ungraded=True),
            Layer(id="yard_crack_light", img=drawn.crack_light(), when=CRACK_OPEN, until=HELD, blend="screen",
                  ungraded=True)]
