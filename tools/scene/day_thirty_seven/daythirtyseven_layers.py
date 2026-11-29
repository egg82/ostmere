"""Day thirty-seven's layers (app/ashfall_app/rules/days/week_six/day_thirty_seven.toml), in the groups build.py splices
into its draw order: the lift head's lamps on the far hill from B26 whenever it is dark, and night 37 (X5): its stars and
its fire. Every condition names an id from that chapter or day thirty-six's, so nothing here shows before B26. The
night's grade is in frame/grades.py; the galleries, the post and the lift head are off the scene (each card's
`no_site`).

Story spoilers (content/team/week-six/week-six.md, Art): never shown to the owner."""
from __future__ import annotations

from PIL import Image

from day_thirty_seven import daythirtyseven_world as world
from draw.parts import FLICKER, firelight
from frame.output import Layer

LIFT_WOKEN = "feature:lift_woken"
"""B26: the lift runs, and its crew keep lamps lit at the lift head from then on."""
NIGHT_37 = "action:night_37"
"""X5's dusk (`clear_clock` 549)."""
DARK_37 = "store:night_37@20"
"""Night 37 once its hidden clock has run its hour, as its grade."""
MORNING_38 = "store:clear_clock@558"
"""Morning 38, which ends night 37 (frame/grades.py `day_38`)."""


def world_layers(backdrop: Image.Image) -> list[Layer]:
    return [Layer(id="stars_37", img=world.stars(backdrop), when=DARK_37, until=MORNING_38)]


def light_layers() -> list[Layer]:
    """The lift head's lamps are a light, so they lie over the haze and the column as the fire's light does."""
    return [
        Layer(id="lift_lamps", img=world.lift_lamps(), when=f"{LIFT_WOKEN}&dark", blend="screen", ungraded=True),
        Layer(id="firelight_dusk_37", flicker=FLICKER, sound="evening", img=firelight(0.7), when=NIGHT_37,
              until=MORNING_38, blend="screen", ungraded=True),
    ]
