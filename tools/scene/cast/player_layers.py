"""The player's own poses and the job conditions that move them (away working, busy at the fire, elsewhere in camp),
which the later days' figures share."""
from __future__ import annotations

from day_eight import dayeight_layers as d8
from day_eleven import dayeleven_layers as d11
from day_four import dayfour_layers as d4
from day_one import dayone_poses
from day_thirty_nine import daythirtynine_layers as d39
from day_three import daythree_layers as d3
from day_twelve import daytwelve_layers as d12
from day_two import daytwo_layers as d2
from cast import sited_work
from draw import props
from draw.figures import figure
from draw.parts import carrying, seated_at_work
from draw.place import BY_FIRE, GAP, LIE, RUBBLE, SEAT, WALL_REST
from frame import trips
from frame.output import Layer

GATHER = "running:gather_wood|running:woodcutting|mix:gather_wood|mix:woodcutting"
SCAVENGE = "running:scavenge|running:forage|mix:scavenge|mix:forage"
AWAY = f"{GATHER}|{SCAVENGE}|{d3.AWAY_JOBS}|{d4.AWAY_JOBS}"
"""The hands are out working: the figure is at the gap or the rubble, so the resting poses step aside."""
KNAP, ROAST, READ, REST = ("running:knap_edge", "running:roast_roots|running:stew", "running:read_by_fire",
                           "running:rest|mix:rest")
DOING = f"{KNAP}|{ROAST}|{READ}|{REST}"
"""The hands are busy at the fire (or resting at the wall): the idle poses give way to the one pose for the job."""


def on_stool(jobs: str) -> str:
    """Any of `jobs` while the stool stands: each term gets its own `&` (which binds tighter than `|`)."""
    return "|".join(f"{job}&feature:stool" for job in jobs.split("|"))


SNARE, LOOK, SIT_UP = "running:set_snare", "running:look_out", "running:sit_up"
BUILDS = {"lean_to": "running:build_lean_to", "larder": "running:build_larder", "smoke_rack": "running:build_smoke_rack"}
ELSEWHERE = "|".join([SNARE, LOOK, *BUILDS.values(), *d2.HANDS_AWAY, *trips.away(trips.TRIPS), *d3.HANDS_AWAY,
                       *d4.HANDS_AWAY, *d8.HANDS_AWAY, *d11.HANDS_AWAY, *d12.HANDS_AWAY])
"""The hands jobs away from the fire (day one's, then day two's): the seated pose gives way while one runs."""
def player_layers() -> list[Layer]:
    """The player's own poses, day one's."""
    return [
        Layer(id="figure_lying", img=figure("dead", LIE), when="always", until="pushes:stand_up@1"),
        Layer(id="figure_arm", img=figure("status (2)", LIE), when="pushes:stand_up@1", until="pushes:stand_up@2"),
        Layer(id="figure_knees", img=figure("crouch (3)", LIE), when="pushes:stand_up@2", until="pushes:stand_up@3"),
        Layer(id="figure_up", img=figure("hit (1)", (LIE[0], LIE[1] + 2)), when="pushes:stand_up@3",
             until=f"project:strike_fire|{AWAY}|{REST}"),
        Layer(id="figure_by_fire", img=figure("status (1)", BY_FIRE, flip=True),
             when="project:strike_fire", until=f"{AWAY}|{DOING}|feature:stool"),
        Layer(id="figure_on_stool", img=figure("crouch (1)", SEAT, tweak=props.seated),
             when="feature:stool", until=f"{AWAY}|{DOING}|{ELSEWHERE}|{SIT_UP}"),
        Layer(id="figure_by_fire_stool_away", img=figure("status (1)", SEAT, flip=True),
             when=d39.STOOL_AWAY, until=f"{AWAY}|{DOING}|{ELSEWHERE}|{SIT_UP}"),
        Layer(id="figure_knapping", img=figure("crouch (3)", BY_FIRE, flip=True, held=[(props.flint(), 4, -14)]),
             when=KNAP, until=f"{AWAY}|feature:stool"),
        Layer(id="figure_knapping_seated", img=seated_at_work("crouch (3)", (props.flint(), 4, -14)),
             when=on_stool(KNAP), until=AWAY),
        Layer(id="figure_roasting", img=figure("crouch (2)", BY_FIRE, flip=True, held=[(props.root_on_stick(), 8, -24)]),
             when=ROAST, until=f"{AWAY}|feature:stool"),
        Layer(id="figure_roasting_seated", img=seated_at_work("crouch (2)", (props.root_on_stick(rising=True), 4, -40)),
             when=on_stool(ROAST), until=AWAY),
        Layer(id="figure_reading", img=figure("crouch (1)", BY_FIRE, flip=True, held=[(props.book(), 5, -30)]),
             when=READ, until=f"{AWAY}|feature:stool"),
        Layer(id="figure_reading_seated", img=seated_at_work("crouch (1)", (props.book(), 5, -30)),
             when=on_stool(READ), until=AWAY),
        Layer(id="figure_resting", img=figure("status (3)", WALL_REST, flip=True),
             when=REST, until=AWAY),
        Layer(id="figure_gathering", img=carrying(GAP), when=GATHER),
        Layer(id="figure_scavenging", img=figure("crouch (2)", RUBBLE, flip=True), when=SCAVENGE, until=GATHER),
        Layer(id="figure_sitting_up", img=dayone_poses.sitting_up(), when=SIT_UP, until=AWAY),
        Layer(id="figure_looking_out", img=dayone_poses.looking_out(), when=LOOK, until=AWAY),
        *[Layer(id=f"figure_building_{b}", img=dayone_poses.building(b), when=c, until=AWAY) for b, c in BUILDS.items()],
        *sited_work.player_layers(),
    ]
