"""Day twenty-two's layers (app/ashfall_app/opening/day_twenty_two.toml), in the groups build.py splices into its draw
order: the Still's fog lying over the camp from I1 to week five's turn (day five's thin haze, the kit having no fog),
the grey film on the racks' meat while the chip `ashed` shows (the meat the rack held, washed grey), and I3's bowl set
upside down on the ring's stones before the hearth until B19 (Four Seasons' small round mound, 1x, doubled to the scene's grain,
in the made things' wood grade). Every condition names an id from that chapter, or the next season's turn that ends it.

Story spoilers (content/team/designs/week-four.md, Art): never shown to the owner."""
from __future__ import annotations

from PIL import Image

from day_four import dayfour_world as world4
from day_one import dayone
from day_two.daytwo import cut
from draw import kit
from draw.place import canvas, put
from draw.tints import WOOD
from frame.output import Layer

STILL = "feature:still"
TURNED = "feature:drift_two"
FILM = (150, 148, 144)
"""The settled ash's grey, laid over the meat."""
SEASONS = "fourseasons_terrain/fourseasons_terrain/tiles_fourseasons/tileB_outside_winter.png"
DOME = (84, 196, 92, 203)
"""The pack's small round mound, flat underneath (1x): a wooden bowl turned over."""
BOWL_AT = (296, 263)
"""The bowl's bottom-centre: on the ring's stones just in front of the hearth, right of the middle."""


def filmed_meat() -> Image.Image:
    meat = dayone.meat_on_rack()
    grey = Image.blend(meat.convert("RGB"), Image.new("RGB", meat.size, FILM), 0.7)
    return kit.keep_alpha(meat, grey)


def upturned_bowl() -> Image.Image:
    bowl = kit.up(kit.grade(cut(SEASONS, DOME), **WOOD))
    out = canvas()
    put(out, bowl, BOWL_AT[0] - bowl.width / 2, BOWL_AT[1] - bowl.height)
    return out


def world_layers() -> list[Layer]:
    return [Layer(id="racks_film", img=filmed_meat(), when="chip:ashed"),
            Layer(id="bowl_upturned", img=upturned_bowl(), when="feature:bowl_found", until="feature:stranger_home")]


def fog_layers(walls: Image.Image) -> list[Layer]:
    return [Layer(id="fog_still", img=world4.fog(1, walls), when=STILL, until=TURNED)]
