"""The player and n1 at the sited cards no day's module poses: while one runs, tapped or on its mix turn, the figure is
drawn at the card's `site`, in one of a few working families shared by every card doing that kind of work. Without a
pose a sited hands card leaves the player undrawn (player_away.py), and n1 stays in an idle pose at the fire.

Every family is a frame the kit draws: the player's battler frames (kneeling, building with a pole, an axe raised, a
book, walking) and his back view with the farm kit's shovel; n1's walking-sheet frame standing, cut short to kneel, or
with day two's hatchet.

Story spoilers: never shown to the owner."""
from __future__ import annotations

from collections.abc import Callable
from typing import NamedTuple

from PIL import Image, ImageOps

from day_one.dayone_poses import N1, build_at
from day_three.daythree_poses import shovel
from day_two.daytwo_poses import AT_LOG, person
from draw import kit, props
from draw.figures import Held, figure, from_behind
from draw.kit import FORT
from frame.output import Layer

Spot = tuple[float, float]


class Work(NamedTuple):
    name: str
    """The layer is `figure_<name>`."""
    family: str
    feet: Spot
    facing: str
    cards: tuple[str, ...]


def _dig(feet: Spot, facing: str) -> Image.Image:
    """Back to the camp, the shovel down at the work, in the hand on the `facing` side."""
    tool = shovel()
    if facing == "right":
        return from_behind(feet, held=[(tool, 6, -tool.height + 2)])
    tool = ImageOps.mirror(tool)
    return from_behind(feet, held=[(tool, -6 - tool.width, -tool.height + 2)])


def _read(feet: Spot, facing: str) -> Image.Image:
    book = props.book()
    right = facing == "right"
    return figure("crouch (1)", feet, flip=right, held=[(book, 5 if right else -5 - book.width, -30)])


def _frame(name: str) -> Callable[[Spot, str], Image.Image]:
    return lambda feet, facing: figure(name, feet, flip=facing == "right")


PLAYER_FAMILIES: dict[str, Callable[[Spot, str], Image.Image]] = {
    "kneel": _frame("crouch (3)"),
    "tend": _frame("crouch (1)"),
    "chop": _frame("atk2 (2)"),
    "reach": _frame("hit (1)"),
    "walk": _frame("walk (2)"),
    "build": lambda feet, facing: build_at(feet, flip=facing == "right"),
    "dig": _dig,
    "read": _read,
}
"""The player's working families: kneeling at ground work, kneeling by a person, an axe raised, reaching to fit something,
walking, building (a pole across the hands), digging and reading."""

PLAYER: tuple[Work, ...] = (
    Work("clearing_a_spot", "kneel", (282, 246), "left", ("clear_spot",)),
    Work("stacking_wood", "build", (198, 168), "left", ("wood_stack",)),
    Work("drying_wood", "build", (196, 166), "left", ("stone_ring",)),
    Work("at_the_pelt", "kneel", (716, 380), "left", ("give_pelt",)),
    Work("cutting_stakes", "chop", (750, 358), "left", ("cut_stakes",)),
    Work("hanging_flaps", "build", (104, 376), "left", ("hide_flaps",)),
    Work("pegging_flaps", "kneel", (90, 404), "left", ("peg_flaps",)),
    Work("picking_fungus", "kneel", (358, 212), "right", ("pick_fungus",)),
    Work("at_the_gap_fire", "kneel", (300, 432), "right", ("gap_fire",)),
    Work("at_the_snare", "kneel", (736, 328), "left", ("set_snare_4", "reset_snares", "snare_line")),
    Work("walking_the_line", "walk", (600, 292), "right", ("walk_the_line",)),
    Work("keeping_vigil", "tend", (172, 174), "left", ("keep_vigil",)),
    Work("making_lamps", "kneel", (290, 172), "left", ("tallow_lamps",)),
    Work("building_at_the_hall", "build", (682, 234), "right",
         ("hall", "hall_hearth", "smoke_hole", "scriptorium", "page_shelf", "door_sacking")),
    Work("reading_at_the_hall", "read", (668, 238), "right", ("read_pages", "read_the_mark")),
    Work("at_the_beds", "kneel", (736, 360), "left", ("reap", "cover_beds", "try_stone", "warm_beds")),
    Work("at_the_smoke_rack", "kneel", (224, 282), "left", ("wash_meat", "stir_air")),
    Work("digging_the_midden", "dig", (592, 272), "right", ("dig_midden",)),
    Work("digging_the_trench", "dig", (550, 232), "left", ("trench",)),
    Work("laying_the_pipe", "kneel", (550, 232), "left", ("forge_pipe",)),
    Work("fitting_the_latch", "reach", (744, 226), "left", ("iron_latch",)),
    Work("tending_the_laid_up", "tend", (262, 364), "left", ("dress_wound", "carry_water")),
    Work("at_the_forge", "kneel", (548, 354), "left",
         ("bind_forge", "iron_pins", "iron_gate", "forge_iron", "iron_tyres", "try_hold", "bind_heat", "hold_shut",
          "ask_old_man")),
    Work("digging_at_the_ruin", "dig", (52, 236), "right", ("dig_hall", "into_the_dig")),
    Work("lashing_the_ladder", "kneel", (64, 238), "right", ("dig_ladder",)),
    Work("at_the_flats", "build", (86, 428), "left", ("causeway", "mark_flats", "flats_poles")),
)
"""Each group of the player's sited cards worked the same way at the same place, and where the player is drawn."""


def _hatchet(facing: str) -> Held:
    """n1's hatchet, Farm and Fort's loose one, held as day two's cutting pose holds it."""
    blade = kit.tile(kit.load(FORT), 5, 15.1, 0.85, 0.65)
    box = blade.getchannel("A").getbbox()
    assert box is not None
    blade = blade.crop(box)
    if facing == "right":
        return blade, 4, -26
    blade = ImageOps.mirror(blade)
    return blade, -4 - blade.width, -26


N1_FAMILIES: dict[str, Callable[[Spot, str], Image.Image]] = {
    "stand": lambda feet, facing: person(N1, facing, feet),
    "kneel": lambda feet, facing: person(N1, facing, feet, drop=9),
    "chop": lambda feet, facing: person(N1, facing, feet, held=[_hatchet(facing)]),
}
"""n1's working families: stood at the work, kneeling (her frame cut short, as the kit has no kneeling frame) and her
hatchet raised."""

N1_WORK: tuple[Work, ...] = (
    Work("n1_at_the_forge", "kneel", (432, 356), "right", ("n1_forge_iron",)),
    Work("n1_tending_the_laid_up", "kneel", (180, 336), "right", ("n1_dress_wound",)),
    Work("n1_at_the_smoke_rack", "kneel", (138, 274), "right", ("n1_wash_meat",)),
    Work("n1_at_the_beds", "stand", (426, 418), "down", ("n1_reap", "n1_cover_beds")),
    Work("n1_stacking_wood", "stand", (150, 172), "right", ("n1_stack_cordwood",)),
    Work("n1_cutting_stakes", "chop", AT_LOG, "left", ("n1_stakes",)),
    Work("n1_on_the_track", "stand", (300, 160), "up", ("n1_field_track",)),
    Work("n1_pegging_flaps", "kneel", (58, 378), "right", ("n1_peg_flaps",)),
)
"""n1's sited cards with no pose of their own, grouped as the player's are. She cuts stakes where she cuts wood, at the
birch, since the stakes' pile is where n12 stands by day."""


def running(cards: tuple[str, ...]) -> str:
    return "|".join(f"{kind}:{card}" for card in cards for kind in ("running", "mix"))


N1_STEP_ASIDE: dict[str, tuple[str, ...]] = {
    layer_id: tuple(running(w.cards) for w in N1_WORK)
    for layer_id in ("figure_n1_by_fire", "figure_n1_by_fire_day_3", "figure_n1_far_side")
}
"""n1's idle poses at the fire (people_hall.IDLE) give way while she works one of these cards."""


def player_layers() -> list[Layer]:
    return [Layer(id=f"figure_{w.name}", img=PLAYER_FAMILIES[w.family](w.feet, w.facing), when=running(w.cards))
            for w in PLAYER]


def n1_layers() -> list[Layer]:
    return [Layer(id=f"figure_{w.name}", img=N1_FAMILIES[w.family](w.feet, w.facing), when=running(w.cards))
            for w in N1_WORK]
