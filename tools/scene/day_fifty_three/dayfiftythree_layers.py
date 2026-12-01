"""Day fifty-three's layers (app/ashfall_app/rules/days/week_eight/day_fifty_three.toml, with the causeway's card and
Lucy's last job from day_fifty_two.toml), in the groups build.py splices into its draw order: the causeway's start at the
scene's bottom-left edge, laid a stretch at a time on its stages over the slurry of the flats' edge, and the poles along
that edge once `flats_poles` is done; n44 sat at the fire from SB-face's hour on `camp_clock` (`fire:william`); from V15
(`far_lights`) a few lights low on the far hill whenever it is dark; at V16's dusk (`week_eight_end`) the wasp in the dry
room's lit window (`window:wasp`). Night 56 and its dusk are in frame/grades.py. V13, V14, SL54, O-price and B37 are
lines; the far end is past the scene's edge (`far_end`'s `no_site`).

Story spoilers (content/team/week-eight/week-eight.md, Art): never shown to the owner."""
from __future__ import annotations

from day_fifty_one.dayfiftyone_layers import CARRIER
from day_fifty_three import dayfiftythree_drawn as drawn
from day_two.daytwo_poses import person
from frame.output import Layer

ROAD = "causeway"
STRETCHES = ((1, 0.3), (4, 0.6), (8, 1.0))
"""The stage each stretch of the causeway shows at, and how far out over the slurry it reaches: the last runs off the
scene's edge."""
AT_THE_FIRE = "feature:face_told&store:camp_clock@96..104"
"""SB-face (`camp_clock` 96, hours since B35) through O-price's hour and a few more: n44 at the fire."""
FIRE_SEAT = (230, 282)
"""Sat at the fire's near left, facing it, between n26 and n5 and clear of the smoke rack."""
FAR_LIGHTS = "feature:far_lights&dark"
"""V15, then every dusk and night: the lights on the far hill."""
WASP = "feature:week_eight_end"
"""V16, at dusk 56: the wasp lands on the scribe's table in the lit window."""


def made_layers() -> list[Layer]:
    out: list[Layer] = []
    for k, (at, f) in enumerate(STRETCHES):
        out.append(Layer(id=f"causeway_{k + 1}", img=drawn.causeway(f), when=f"pushes:{ROAD}@{at}"))
        if k + 1 < len(STRETCHES):
            out[-1]["until"] = f"pushes:{ROAD}@{STRETCHES[k + 1][0]}"
    return [*out, Layer(id="flats_poles", img=drawn.poles(), when="project:flats_poles")]


def figure_layers() -> list[Layer]:
    return [Layer(id="figure_n44_at_the_fire", img=person(CARRIER, "right", FIRE_SEAT, drop=9), when=AT_THE_FIRE)]


def light_layers() -> list[Layer]:
    """The far hill's lights, then the wasp: drawn after the dry room's lit window, ungraded, so it reads dark on the
    lit panes rather than lit by them."""
    return [Layer(id="far_lights", img=drawn.far_lights(), when=FAR_LIGHTS, blend="screen", ungraded=True),
            Layer(id="wasp_window", img=drawn.wasp(), when=WASP, ungraded=True)]
