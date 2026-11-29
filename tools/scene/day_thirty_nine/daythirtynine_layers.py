"""Day thirty-nine's layers (app/ashfall_app/rules/days/week_six/day_thirty_nine.toml), in the groups build.py splices
into its draw order: the forge at the trench's end once P7's last stage is laid, its coals and glow from B29, the
tracker laid up by the fire (`fire:laid_up`) and on the hall's step with a stick (`step:stick`), the people from the
road at the forge as it is lit, the smith at the forge (`forge:first`) and carrying the stool (`yard:stool`), the stool's
iron foot from X15, and night 42's stars and dusk fire. Every condition names an id from that chapter or day
thirty-eight's. The night's grade is in frame/grades.py; the road's fire and the pot are lines only (week-six.md, Art).

Story spoilers (content/team/week-six/week-six.md, Art): never shown to the owner."""
from __future__ import annotations

from PIL import Image

from day_forty_three.dayfortythree_layers import STILL_THREE
from day_thirty.daythirty_layers import TRACKER_LANES
from day_thirty_eight.daythirtyeight_made import STAGES
from day_thirty_nine import daythirtynine_made as made
from day_thirty_nine import daythirtynine_poses as poses
from day_thirty_seven import daythirtyseven_world as world
from cast import roles
from draw.parts import FLICKER, firelight
from frame.output import Layer

PIPE_LAID = f"pushes:forge_pipe@{STAGES}"
"""P7's last stage: the pipe comes up at the trench's end, where the forge's pit stands for A48 (`bind_forge`)."""
FORGE_LIT = "feature:forge_lit"
"""B29, at A48's finish."""
LAID_UP = "chip:laid_up"
"""B28's cost: the tracker lies by the fire while the mending holds (`laid_up`, shown while `mend` is above 0)."""
TRACKER_UP = "feature:tracker_up"
"""X11: the tracker sits up, and is on the hall's step with a stick while the mending still holds."""
STICK = f"{TRACKER_UP}&{LAID_UP}&day"
ARRIVED = f"{FORGE_LIT}&store:forge_clock@0..2"
"""B29's first hours, before the smith's ask: the people from the road stand at the forge."""
FIRST = f"{FORGE_LIT}&store:forge_clock@2..8"
"""O-first-iron's gate (B29 + 2 h) until X14: the smith at the forge."""
STOOL_AWAY = "feature:stool_taken&store:forge_clock@8..11"
"""X14 (B29 + 8 h) and its next hours: the smith carries the stool from the fire across the yard."""
IRON_FOOT = "feature:week_six_end"
"""X15: the stool is back by the fire with its iron foot."""
NIGHT_42 = "action:night_42"
"""Dusk 42."""
DARK_42 = "store:night_42@20"
"""Night 42 once its hidden clock has run its hour, as its grade. Week seven's turn (W1) is the morning that ends it, as it ends the grade."""
SMITH_LANES = ("n1", "n2", "n3", "n5", "n6", "n7", "n8", "n9", "n10", "n12", "n13", "n14", "n15", "n23")
"""The lanes B29's cast can pick (a lane with `{lane}_dig_ore` or `{lane}_walk_seams`, day_thirty_nine.toml `t_b29`):
the cast unlocks `smith_<lane>`, which takes that person from their other poses while the smith's poses show."""
ROAD = ("n29", "n30")


def made_layers() -> list[Layer]:
    return [
        Layer(id="forge_pit", img=made.pit(), when=PIPE_LAID),
        Layer(id="forge_coals", img=made.coals(), when=FORGE_LIT),
        Layer(id="stool_iron", img=made.iron_stool(), when=f"feature:stool&{IRON_FOOT}"),
    ]


def world_layers(backdrop: Image.Image) -> list[Layer]:
    return [Layer(id="stars_42", img=world.stars(backdrop), when=DARK_42, until=STILL_THREE)]


def figure_layers() -> list[Layer]:
    return [
        Layer(id="figure_tracker_laid_up", img=poses.laid_up(), when=LAID_UP, until=TRACKER_UP),
        Layer(id="figure_tracker_on_the_step", img=poses.on_the_step(), when=STICK),
        *[Layer(id=f"figure_{n}_at_the_forge", img=poses.at_the_forge(n), when=f"joined:{n}&{ARRIVED}") for n in ROAD],
        Layer(id="figure_n26_by_fire", img=poses.n26_at_fire(), when="joined:n26"),
        Layer(id="figure_smith_forging", img=poses.forging(), when=FIRST),
        Layer(id="figure_smith_carrying_stool", img=poses.carrying_stool(), when=STOOL_AWAY),
    ]


def light_layers() -> list[Layer]:
    """The forge's glow and night 42's dusk fire are lights, laid over everything as the fire's light is."""
    return [
        Layer(id="forge_glow", flicker=FLICKER, img=made.glow(0.7), when=FORGE_LIT, blend="screen", ungraded=True),
        Layer(id="firelight_dusk_42", flicker=FLICKER, sound="evening", img=firelight(0.7), when=NIGHT_42,
              until=STILL_THREE, blend="screen", ungraded=True),
    ]


def _merged(*tables: dict[str, tuple[str, ...]]) -> dict[str, tuple[str, ...]]:
    out: dict[str, tuple[str, ...]] = {}
    for table in tables:
        for layer_id, moments in table.items():
            out[layer_id] = (*out.get(layer_id, ()), *moments)
    return out


SEATED = ("figure_on_stool", "figure_knapping_seated", "figure_roasting_seated", "figure_reading_seated")
STEP_ASIDE = _merged(
    {"stool": (STOOL_AWAY, IRON_FOOT), **{layer_id: (STOOL_AWAY,) for layer_id in SEATED}},
    {layer_id: (ARRIVED,) for n in ROAD for layer_id in roles.poses_of(n)},
    roles.step_aside("tracker", TRACKER_LANES, (LAID_UP,)),
    roles.step_aside("smith", SMITH_LANES, (FIRST, STOOL_AWAY)),
)
"""The stool leaves the fire while the smith carries it, and gives way to the iron-footed one; the player's seat goes
with it (build.py stands the player at the fire meanwhile). The people from the road leave their work poses while they
stand at the forge; the cast tracker leaves their other poses while laid up or on the step, and the cast smith while at
the forge or carrying the stool."""
