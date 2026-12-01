"""Day fifty-one's layers (app/ashfall_app/rules/days/week_eight/day_fifty_one.toml), in the group build.py splices into its
draw order: n44 by the gate with a sack, heading out, from V5 (`camp_laid`) until V6's hour on `knot_clock`
(`gate:carrier`). The camp, its watch, the raid, the quarry, the trade and the elder are at the spring under the far hill
(each card's `no_site`), so V4, SL52, V6, V7 and B35 are lines; V4's figure is day fifty's (`figure_n43_at_work`). n44 is
the monsters kit's bald, white-bearded man in a brown tunic, with day four's sack.

Story spoilers (content/team/week-eight/week-eight.md, Art): never shown to the owner."""
from __future__ import annotations

from PIL import Image

from day_four.dayfour_poses import sack
from day_two.daytwo_poses import Who, person
from frame.output import Layer

MONSTERS = "tf_monsters_assetpack/tf_monsters_assetpack/TimeFantasy_Monsters/1x/"
CARRIER: Who = (MONSTERS + "npc5.png", 0)
"""A bald old man with a white beard, in a brown tunic."""
AT_THE_GATE = "feature:camp_laid&store:knot_clock@6..14"
"""V5 (`knot_clock` 6, hours since B34) until V6's hour: SL52 at 10 tells of him carrying up the camp road."""
FEET = (346, 172)
"""Right of the gate, clear of its lamps and the fire's stones, on his way out to the camp."""


def carrying() -> Image.Image:
    """Facing the gate, the sack in his hand as day four's woman carries hers."""
    bag = sack()
    return person(CARRIER, "left", FEET, held=[(bag, -bag.width - 4, -bag.height - 8)])


def figure_layers() -> list[Layer]:
    return [Layer(id="figure_n44_at_the_gate", img=carrying(), when=AT_THE_GATE, until="dark")]
