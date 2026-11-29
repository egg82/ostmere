"""Day thirty-six's layers (app/ashfall_app/rules/days/week_six/day_thirty_six.toml), in the groups build.py splices into
its draw order: the white column over the far hill from X1 (`horizon:steam`) and SL42's n14 and n15 at the fire
(`fire:wrap`). Every condition names an id from that chapter, so nothing here shows before day thirty-six. The Clear's
grade is in frame/grades.py; the shaft and its build are off the scene (`builds.NO_SCENE`).

Story spoilers (content/team/week-six/week-six.md, Art): never shown to the owner."""
from __future__ import annotations

from day_forty_three.dayfortythree_layers import STILL_THREE
from day_thirty_six import daythirtysix_poses as poses
from frame.output import Layer

CLEAR_TWO = "feature:clear_two"
"""X1, the Clear's second turn. The column stands until the Still's turn (W1), when the lid takes its place."""
WRAP = f"{CLEAR_TWO}&store:clear_clock@505..509"
"""SL42 (`t_fiddle_wrapped` at `clear_clock` 505) and its next hours: n14 and n15 at the fire with the fiddle."""


def world_layers() -> list[Layer]:
    return [Layer(id="horizon_steam", img=poses.steam_column(), when=CLEAR_TWO, until=STILL_THREE)]


def figure_layers() -> list[Layer]:
    return [Layer(id="figure_fire_wrap", img=poses.wrapping(), when=WRAP)]


STEP_ASIDE: dict[str, tuple[str, ...]] = {
    "figure_n14_at_work": (WRAP,), "figure_n14_fishing": (WRAP,),
    "figure_n15_at_work": (WRAP,), "figure_n15_at_the_pot": (WRAP,),
    "figure_yard_night": (CLEAR_TWO,),
}
"""n14's and n15's other poses give way while they are at the fire; night 35's crowd in the yard goes back to its places
at the turn's morning (that night has no morning of its own in week five)."""
