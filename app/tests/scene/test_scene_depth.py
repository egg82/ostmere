"""tools/scene/audits/depth.py: the generator marks which layers the page depth-sorts and gives each its ground-contact `base`,
and draw_order is the page's rule (scene/manifest.ts depthOrder), so the previews match the page."""
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

SCENE = Path(__file__).resolve().parent.parents[2] / "tools" / "scene"
sys.path.insert(0, str(SCENE))
import build   # tools/scene, on the path from the line above
from audits import depth
from frame.output import Entry


def entry(layer_id: str, blend: str = "") -> Entry:
    made = Entry(id=layer_id, src=f"{layer_id}.png", x=0, y=0, when="always")
    if blend:
        made["blend"] = blend
    return made


def camp() -> tuple[list[Entry], dict[str, int]]:
    ids = ["ruin", "cleared", "fireback", "figure_gathering", "bay", "pelt_in_bay_1", "firelight", "ash"]
    bottoms = {"ruin": 288, "cleared": 265, "fireback": 190, "figure_gathering": 171, "bay": 282, "pelt_in_bay_1": 280,
               "firelight": 288, "ash": 288}
    entries = [entry(i, "screen" if i == "firelight" else "") for i in ids]
    entries[ids.index("firelight")]["ungraded"] = True
    return entries, bottoms


def arranged(glows: tuple[str, ...] = ()) -> list[Entry]:
    """The camp and every name the tables hold, listed after it; `glows` among them as graded screen-blended layers."""
    entries, bottoms = camp()
    stale = depth.FLAT | depth.OVERLAY | depth.BASE_OVERRIDE.keys() | depth.PART_OF.keys() | set(depth.PART_OF.values())
    for name in sorted((stale | set(glows)) - set(bottoms)):
        entries.append(entry(name, "screen" if name in glows else ""))
        bottoms[name] = 100
    return depth.arrange(entries, bottoms)


GROUND_GLOWS = ("crack_glow", "warm_glow", "warm_glow_5", "warm_glow_6", "warm_glow_7", "warm_glow_12", "warm_glow_14")
"""The warm ground's rings of light, each night they come back, and the slab's cracks: they lie in the ground."""


def test_the_warm_grounds_glows_are_drawn_under_what_stands_every_night():
    """Listed after the figures, as the nights' lights are, each glow is still drawn before every standing layer."""
    order = [e["id"] for e in depth.draw_order(arranged(GROUND_GLOWS))]
    first_standing = min(order.index(i) for i in ("fireback", "figure_gathering", "bay"))
    assert [g for g in GROUND_GLOWS if order.index(g) > first_standing] == []


def test_a_graded_glow_named_in_neither_table_fails_the_build():
    """The planted failure: a new night's copy of the glow, named nowhere, would be drawn over the figures by default.
    Controls: an ungraded glow (a light, the camp's firelight) needs no name, and the named glows pass."""
    entries, bottoms = camp()
    entries.append(entry("warm_glow_99", "screen"))
    bottoms["warm_glow_99"] = 100
    assert depth.unplaced_glows(entries) == ["warm_glow_99"]
    assert depth.unplaced_glows(arranged(GROUND_GLOWS)) == []
    full = arranged()
    with pytest.raises(ValueError, match="warm_glow_99"):
        depth.arrange([*full, entry("warm_glow_99", "screen")], {**{e["id"]: 100 for e in full}, "warm_glow_99": 100})


def test_every_graded_glow_among_the_scenes_lights_is_placed():
    """The nights' lights, where each night's copy of the glow is added: every graded glow there is named in a table.
    Control: the lights hold graded glows to check."""
    lights = build.light_layers()
    assert [layer["id"] for layer in lights if layer.get("blend") and not layer.get("ungraded")], "no graded glow among the lights"
    assert depth.unplaced_glows(lights) == []


def test_flat_ground_comes_first_and_overlays_last_with_no_base():
    got = arranged()
    kinds = ["flat" if e["id"] in depth.FLAT else "over" if "base" not in e else "sorted" for e in got]
    assert kinds == sorted(kinds, key=["flat", "sorted", "over"].index)
    assert {"flat", "sorted", "over"} == set(kinds)
    assert all("base" not in e for e in got if e["id"] in depth.FLAT or e["id"] in depth.OVERLAY)


def test_a_standing_layer_takes_its_lowest_pixel_as_base_and_a_part_takes_its_parents_if_larger():
    base = {e["id"]: e.get("base") for e in arranged()}
    assert (base["fireback"], base["figure_gathering"]) == (190, 171)
    assert base["pelt_in_bay_1"] == base["bay"] == 282


def test_the_figure_at_the_gap_is_drawn_behind_the_fireback():
    order = [e["id"] for e in depth.draw_order(arranged())]
    assert order.index("figure_gathering") < order.index("fireback")


def test_a_part_stays_over_its_parent_and_unbased_layers_never_move():
    got = arranged()
    order = [e["id"] for e in depth.draw_order(got)]
    assert order.index("bay") < order.index("pelt_in_bay_1")
    assert [i for i in order if i in depth.FLAT] == [e["id"] for e in got if e["id"] in depth.FLAT]
    assert order.index("ash") > order.index("fireback") and order.index("firelight") > order.index("pelt_in_bay_1")


def test_a_name_the_scene_no_longer_has_fails_the_build():
    """The control: arrange refuses a table that names a missing layer, rather than silently not sorting it."""
    entries, bottoms = camp()
    with pytest.raises(ValueError):
        depth.arrange(entries, bottoms)


def test_a_body_by_the_larder_keeps_its_override_base():
    base = {e["id"]: e.get("base") for e in arranged()}
    assert base["vigil_body"] == base["figure_lying_apart"] == 204


def standing(layer_id: str, base: int, pass_: str = "base", blend: str = "") -> Entry:
    made = entry(layer_id, blend)
    made["base"] = base
    if pass_ == "ungraded":
        made["ungraded"] = True
    if pass_ == "front":
        made["front"] = True
    return made


def everywhere(a: str, b: str) -> bool:
    """Every pair's pixels meet."""
    return True


def nowhere(a: str, b: str) -> bool:
    return False


def test_the_lit_fire_drawn_over_a_nearer_wall_is_misdrawn():
    """The page draws ungraded layers after every graded one: a wall standing nearer than the fire is hidden by it."""
    layers = [entry("ruin"), standing("near_wall", 249), standing("fire_lit", 243, "ungraded")]
    assert depth.misdrawn(layers, everywhere) == [("near_wall", "fire_lit")]


def test_a_front_layer_over_a_nearer_figure_is_misdrawn_and_one_behind_is_not():
    layers = [standing("figure_near", 260), standing("figure_far", 200), standing("wall_front", 249, "front")]
    assert depth.misdrawn(layers, everywhere) == [("figure_near", "wall_front")]


def test_flat_ground_lights_and_pixels_that_never_meet_are_not_misdrawn():
    """Controls: flat ground lies under the fire, a glow is not a thing, and layers apart cannot hide each other."""
    glow = entry("firelight", "screen")
    glow["ungraded"] = True
    layers = [entry("cleared"), standing("fire_lit", 243, "ungraded"), standing("near_wall", 249), glow]
    assert depth.misdrawn([layers[0], layers[1], layers[3]], everywhere) == []
    assert depth.misdrawn(layers, nowhere) == []


def test_the_near_wall_in_front_of_the_lit_fire_is_drawn_after_it():
    layers = [standing("fire_lit", 243, "ungraded"), standing("clay_hearth_1_front", 249, "front")]
    assert depth.misdrawn(layers, everywhere) == []


def footing_on(*pairs: tuple[str, str]) -> Callable[[str, str], bool]:
    return lambda figure, wall: (figure, wall) in pairs


def test_a_seat_on_the_fireback_or_a_hearth_course_is_a_figure_on_a_wall():
    """The planted failure: a seat whose legs lie on the mound (it stands in front of it) or on a ground-flat hearth
    course, which every figure is drawn over."""
    layers = [entry("clay_hearth_2"), standing("fireback", 190), standing("figure_seated", 193)]
    on = footing_on(("figure_seated", "fireback"), ("figure_seated", "clay_hearth_2"))
    assert depth.on_walls(layers, on) == [("figure_seated", "clay_hearth_2"), ("figure_seated", "fireback")]


def test_feet_clear_of_a_wall_or_hidden_behind_it_are_not_on_it():
    """Controls: a figure whose footing meets no wall pixel, one behind a based wall (its feet are hidden by it), and
    things that are not figures on a wall are all fine."""
    layers = [standing("fireback", 190), standing("figure_gathering", 171), standing("figure_seated", 193),
              standing("birch_log", 210)]
    assert depth.on_walls(layers, footing_on(("figure_gathering", "fireback"))) == []
    assert depth.on_walls(layers, footing_on(("birch_log", "fireback"))) == []
    assert depth.on_walls(layers, lambda a, b: False) == []


def open_fire(layer_id: str, base: int) -> Entry:
    made = standing(layer_id, base)
    made["open_fire"] = True
    return made


def test_an_open_fire_meeting_a_wall_is_reported_and_one_clear_of_it_is_not():
    """The planted failure: a layer authored `open_fire` on the fireback or a hearth course, whatever its id; controls:
    clear of both, and another layer on a wall is not a fire."""
    layers = [entry("clay_hearth_2"), standing("fireback", 190), open_fire("any_fire", 205), standing("birch_log", 210)]
    on = footing_on(("any_fire", "fireback"), ("any_fire", "clay_hearth_2"), ("birch_log", "fireback"))
    assert depth.fire_on_walls(layers, on) == [("any_fire", "clay_hearth_2"), ("any_fire", "fireback")]
    assert depth.fire_on_walls(layers, lambda a, b: False) == []
    assert depth.fire_on_walls([standing("watch_ring", 205), *layers[:2]], lambda a, b: True) == []


def test_a_wall_name_gone_from_the_whole_scene_is_reported():
    """The control: the walls the footing check relies on are checked against every layer of the scene, not each
    stage's, and a gone name is named; so is a scene where no layer is an `open_fire` (the fire check would see nothing)."""
    fire = open_fire("any_fire", 205)
    walls = [entry(name) for name in depth.WALLS]
    assert depth.missing_walls([e for e in walls if e["id"] != "fireback"] + [fire]) == ["fireback"]
    assert depth.missing_walls(walls) == ["open_fire"]
    assert depth.missing_walls([*walls, fire]) == []

