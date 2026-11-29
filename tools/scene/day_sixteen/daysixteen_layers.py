"""Days sixteen to nineteen's layers (content/team/designs/week-three.md, Art; ids from
app/ashfall_app/opening/{day_sixteen,day_nineteen}.toml), in the group build.py splices into its draw order: past the
walls, the road's four states by its stages, its two over the top, and the cloths on its markers; and, in a group of its
own behind the palisade, two grey wolves sat outside the gate in the dark from the season's threat step (`t_pack_clear`
reads `clear_clock` at 40; the scene reads the same), fainter in week four's fog, gone at week five's turn. Every
condition names an id from those chapters, so nothing here shows before day sixteen.

Story spoilers: never shown to the owner."""
from __future__ import annotations

from PIL import Image

from day_four.dayfour_creatures import wolf
from day_sixteen import daysixteen_made as made
from day_twelve.daytwelve_world import GREY
from draw import kit
from draw.place import canvas, put
from frame.output import Layer

STEP = "store:clear_clock@40"
"""The season's threat step (day_sixteen.toml `t_pack_clear`)."""
STILL, TURNED = "feature:still", "feature:drift_two"
AT_GATE = ((282, 109), (300, 110))
"""Where the two sit: on the ground just beyond the gate, their feet behind the leaf's points (any lower and the leaf,
which stands taller than a sat wolf, hides them)."""
FAR = 0.8
"""Beyond the back line, a little smaller than the camp's own (dayeight_poses.GATE_SCALE)."""
FOG_ALPHA = 0.5
"""How much of them shows through week four's fog."""

ROAD = (3, 6, 8, 10)
"""The road's stages each state shows from (week-three.md, Art: four states)."""
OVER = (3, 6)
"""The stretches of the way over the top each of its states shows from."""


def _states(card: str, ids: list[str], stages: tuple[int, ...], walls: Image.Image) -> list[Layer]:
    """One layer per state, each shown from its stage until the next state's."""
    return [
        *[Layer(id=i, img=made.road(i, walls), when=f"pushes:{card}@{at}", until=f"pushes:{card}@{until}")
          for i, at, until in zip(ids, stages, stages[1:])],
        Layer(id=ids[-1], img=made.road(ids[-1], walls), when=f"pushes:{card}@{stages[-1]}"),
    ]


def _two_at_gate(alpha: float = 1.0) -> Image.Image:
    """The pack's wolf in the grey of day twelve's, front view, facing in: two of it, sat outside the gate."""
    out = canvas()
    for x, feet in AT_GATE:
        sprite = wolf("down", (x, feet), coat=GREY)
        box = sprite.getchannel("A").getbbox()
        assert box is not None
        piece = sprite.crop(box)
        piece = kit.resize(piece, (round(piece.width * FAR), round(piece.height * FAR)))
        put(out, piece, x - piece.width / 2, feet - piece.height)
    if alpha < 1.0:
        out.putalpha(kit.point(out.getchannel("A"), lambda a: round(a * alpha)))
    return out


def gate_layers() -> list[Layer]:
    return [
        Layer(id="wolves_gate", img=_two_at_gate(), when=f"{STEP}&dark", until=STILL),
        Layer(id="wolves_gate_fog", img=_two_at_gate(FOG_ALPHA), when=f"{STEP}&{STILL}&dark", until=TURNED),
    ]


def world_layers(walls: Image.Image) -> list[Layer]:
    return [
        *_states("cut_road", [f"road_{n}" for n in (1, 2, 3, 4)], ROAD, walls),
        *_states("cut_over", ["road_over_1", "road_over_2"], OVER, walls),
        Layer(id="road_cloths", img=made.cloths(walls), when="project:road_cloths"),
    ]
