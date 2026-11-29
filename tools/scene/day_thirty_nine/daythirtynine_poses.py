"""Day thirty-nine's figures: the tracker laid up in a bedroll by the fire and then sat on the hall's step with a stick,
the people from the road standing at the forge as it is lit, `n26` at the fire from then, and the smith at the forge's
mouth and carrying the stool across the yard. The tracker and the smith are cast from whichever lane the save's
history picks, so each is a figure of its own, the same whoever it is: the tracker the hooded cloak of B23's tracks
(day_thirty_poses.TRACKER), the smith a bare-armed worker no one else in the camp wears. Every figure is the kit's; the
bedroll is day eleven's, the stick day three's and the stool the camp's own.

Story spoilers (content/team/week-six/week-six.md, Art): never shown to the owner."""
from __future__ import annotations

from PIL import Image

from cast.people_moments import ARRIVALS, SHEETS
from day_eleven.dayeleven_poses import lying
from day_thirty.daythirty_poses import TRACKER
from day_thirty_nine.daythirtynine_made import FOOT
from day_three.daythree_poses import staff
from day_two.daytwo_poses import Who, person
from draw import kit
from draw.parts import stool

SMITH: Who = (SHEETS + "chara5.png", 2)
LAID_UP_AT = (198, 298)
"""The bedroll's top-left: on the open ground left of the fire, below the pegged pelts, clear of the people at the fire."""
STEP_AT = (682, 228)
"""The tracker's feet on the hall's step, to the left of its door."""
AT_THE_FORGE = {"n29": (FOOT[0] - 56, FOOT[1] + 12, "right"), "n30": (548, 352, "left")}
"""Where two of the people from the road stand as the forge is lit: either side of it, facing it, its mouth between
them."""
N26_AT_FIRE = (210, 230)
"""`n26`'s feet at the fire's west side, between the wood and the smoking rack, where no one else stands idle."""
FORGING_AT = (FOOT[0] - 18, FOOT[1] + 2)
"""The smith's feet before the forge's left side, by the anvil, back to the camp."""
CARRYING_AT = (400, 410)
"""The smith's feet on the open yard below the fire, on the way to the forge."""


def laid_up() -> Image.Image:
    return lying(TRACKER, LAID_UP_AT)


def on_the_step() -> Image.Image:
    stick = staff()
    stick = kit.resize(stick, (stick.width, stick.height * 3 // 4))
    return person(TRACKER, "down", STEP_AT, drop=7, held=[(stick, 9, -stick.height - 4)])


def at_the_forge(lane: str) -> Image.Image:
    x, y, facing = AT_THE_FORGE[lane]
    return person(ARRIVALS[lane], facing, (x, y))


def n26_at_fire() -> Image.Image:
    return person(ARRIVALS["n26"], "right", N26_AT_FIRE)


def forging() -> Image.Image:
    return person(SMITH, "up", FORGING_AT)


def carrying_stool() -> Image.Image:
    seat = stool()
    box = seat.getchannel("A").getbbox()
    assert box is not None
    seat = seat.crop(box)
    return person(SMITH, "right", CARRYING_AT, held=[(seat, 6, -seat.height - 16)])
