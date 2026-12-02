"""Build the preview's scene: graded PNG layers, a manifest the page reads, and one composite per stage to judge by.

    python tools/scene/build.py            # layers + manifest into $ASHFALL_ASSETS/art/scene/, composites into
                                           # $ASHFALL_ASSETS/previews/scene/ (default ~/.local/share/ostmere/assets)
Needs Pillow and the Time Fantasy packs (~/src/time-fantasy, or TIME_FANTASY=...). Deterministic: one seed, no clock.

Output never goes in git or the image (docs/engineering.md): the assets tree is seeded onto the volume the pods
mount, and the page fetches the manifest from /assets/art/scene/manifest.json.
"""
from __future__ import annotations

import hashlib
import random

from PIL import Image, ImageChops

from audits import builds
from day_one import dayone
from audits import depth
from day_one import dayone_poses
from day_eight import dayeight_layers as d8
from day_eleven import dayeleven_layers as d11
from day_fifteen import dayfifteen_layers as d15
from day_sixteen import daysixteen_layers as d16
from day_twenty_five import daytwentyfive_layers as d25
from day_twenty_seven import daytwentyseven_layers as d27
from day_twenty_two import daytwentytwo_layers as d22
from day_twenty_nine import daytwentynine_layers as d29
from day_thirty import daythirty_layers as d30
from day_thirty_one import daythirtyone_layers as d31
from day_thirty_three import daythirtythree_layers as d33
from day_thirty_six import daythirtysix_layers as d36
from day_thirty_seven import daythirtyseven_layers as d37
from day_thirty_eight import daythirtyeight_layers as d38
from day_thirty_nine import daythirtynine_layers as d39
from day_forty_three import dayfortythree_layers as d43
from day_forty_four import dayfortyfour_layers as d44
from day_forty_five import dayfortyfive_layers as d45
from day_forty_six import dayfortysix_layers as d46
from day_fifty import dayfifty_layers as d50
from day_fifty_one import dayfiftyone_layers as d51
from day_fifty_two import dayfiftytwo_layers as d52
from day_fifty_three import dayfiftythree_layers as d53
from day_twelve import daytwelve_layers as d12
from day_four import dayfour_layers as d4
from day_three import daythree_layers as d3
from day_two import daytwo_layers as d2
from day_one import dayone_world as world
from draw import night
from cast import give_way
from cast.player_layers import AWAY, BUILDS, SNARE, player_layers
from cast import people_day
from cast import player_away
from cast import people_hall
from cast import people_layers
from frame.lights import day_lights
from frame.output import OUT, Entry, Layer, bake, check_builds, check_conditions, check_crowd, check_depth, check_footing, write_manifest, write_previews
from draw.parts import (EAVE, EAVE_Y, ROOF_X, at_fire, base, birch, campfire_split, cleared, damp_heap, dry_stack, fireback, FLICKER, firelight,
                   rack, ruin, stones_heap, stool, wood_drying)
from draw.place import H, LIP, LOWEST_HEAD, RIDGE, SLAB, W, specks
from draw.tints import WOOD

SEED = 7


SMOKING = "running:smoke_catch|running:smoke_roots"
BIRCH = "project:woodcutting|running:n1_cut"


def layers(rng: random.Random) -> list[Layer]:
    """Every layer in draw order. `when` shows it, `until` hides it again (see the manifest's `conditions`)."""
    walls = ruin().getchannel("A")
    every = people_layers.step_aside([*_ground_layers(rng, walls), *player_layers(), *_people_layers(walls),
                                      *people_layers.people_layers(walls), *light_layers()])
    return player_away.step_away(d50.end_the_still(builds.retire(people_hall.at_home(give_way.step_aside_late(people_day.at_work(every))))))


def _ground_layers(rng: random.Random, walls: Image.Image) -> list[Layer]:
    """The ruin and the world beyond it, then everything on the ground: heaps, the fire, the builds."""
    ring, laid = campfire_split("camp_campfire_unlit")
    _, lit = campfire_split("camp_campfire_lit")
    made = {"lean_to": dayone.lean_to(), "larder": dayone.larder(WOOD), "smoke_rack": dayone.smoke_rack()}
    backdrop, rim_haze = base(rng)
    return [
        Layer(id="ruin", img=backdrop, when="always"),
        Layer(id="rim_haze", img=rim_haze, when="always"),
        *[Layer(id=f"valley_fog_{i + 1}", img=img, when="project:look_out") for i, img in enumerate(world.valley_fog(walls))],
        *[Layer(id=f"stream_steam_{i + 1}", img=img, when="project:look_out")
          for i, img in enumerate(world.stream_steam(walls))],
        Layer(id="ridge_shape", img=world.ridge_shape(walls), when="feature:morning", until="feature:night_2_sound"),
        *d2.world_layers(walls),
        *d3.world_layers(walls),
        *d4.world_layers(walls),
        *d16.gate_layers(),
        *d8.world_layers(walls),
        *d16.world_layers(walls),
        *d25.world_layers(),
        *d30.world_layers(),
        *d37.world_layers(backdrop),
        *d39.world_layers(backdrop),
        *d36.world_layers(),
        *d43.world_layers(walls),
        *d50.world_layers(),
        Layer(id="roof_posts", img=dayone.roof_posts(EAVE_Y, int(LIP) + 2 + EAVE, (ROOF_X[0] + 24, ROOF_X[1] - 14)),
              when="always"),
        Layer(id="cleared", img=cleared(rng), when="pushes:clear_spot@2"),
        Layer(id="crack_glow", img=night.crack_glow((W, H), SLAB, 146, SEED), when="end:showing", until="feature:morning", blend="screen"),
        *d3.ground_light_layers(),
        *d4.ground_light_layers(),
        Layer(id="prints", img=world.prints(world.PRINTS), when="feature:prints"),
        *d45.ground_layers(),
        *d46.world_layers(),
        Layer(id="damp_wood_1", img=damp_heap(0), when="store:damp_wood"),
        Layer(id="damp_wood_2", img=damp_heap(1), when="store:damp_wood@4"),
        Layer(id="damp_wood_3", img=damp_heap(2), when="store:damp_wood@8"),
        Layer(id="stones_1", img=stones_heap(0), when="store:stones"),
        Layer(id="stones_2", img=stones_heap(1), when="store:stones@3"),
        Layer(id="stones_3", img=stones_heap(2), when="store:stones@6"),
        Layer(id="dry_wood_1", img=dry_stack(0), when="store:dry_wood"),
        Layer(id="dry_wood_2", img=dry_stack(1), when="store:dry_wood@4"),
        Layer(id="wood_drying", img=wood_drying(), when="running:lay_to_dry"),
        Layer(id="rack", img=rack(), when="running:lay_to_dry|project:lay_to_dry"),
        Layer(id="fireback", img=fireback(), when="project:build_fireback"),
        Layer(id="ring", img=at_fire(ring), when="project:ring_it"),
        Layer(id="fire_laid", img=at_fire(laid), when="project:ring_it", until="project:strike_fire"),
        *d3.hearth_layers(),
        *d4.hearth_layers(),
        Layer(id="fire_lit", img=at_fire(lit), when="project:strike_fire", ungraded=True),
        Layer(id="stool", img=stool(), when="feature:stool"),
        *d3.under_layers(),
        Layer(id="lean_to", img=made["lean_to"], when="feature:lean_to"),
        Layer(id="larder", img=made["larder"], when="feature:larder"),
        Layer(id="smoke_rack", img=made["smoke_rack"], when="feature:smoke_rack"),
        *[Layer(id=f"{b}_ghost", img=dayone.ghost(made[b]), when=c, until=f"feature:{b}") for b, c in BUILDS.items()],
        *d2.made_layers(),
        *d3.made_layers(),
        *d4.made_layers(),
        *d8.made_layers(),
        *d11.made_layers(),
        *d12.made_layers(),
        *d15.made_layers(),
        *d29.made_layers(),
        *d31.made_layers(),
        *d38.made_layers(),
        *d39.made_layers(),
        *d52.made_layers(),
        *d53.made_layers(),
        *d4.hang_layers(dayone.meat_on_rack()),
        *d22.world_layers(),
    ]


def _people_layers(walls: Image.Image) -> list[Layer]:
    """Lucy's first poses, the birch and the snares, every later day's figures, the beasts, the fog and the smoke."""
    return [
        Layer(id="figure_n1_walking", img=dayone_poses.n1_walking(), when="running:take_stock", until="feature:n1"),
        Layer(id="figure_n1_by_fire", img=dayone_poses.n1_by_fire(), when="feature:n1", until=d2.N1_BUSY),
        Layer(id="birch_log", img=birch(0), when=BIRCH),
        Layer(id="birch_stump", img=birch(1), when=BIRCH),
        *d8.birch_layers(birch(0), birch(1), BIRCH),
        *d12.birch_layers(birch(0), birch(1), BIRCH),
        *[Layer(id=f"snare_{i + 1}", img=dayone.snare(i), when=f"pushes:set_snare@{i + 1}") for i in range(3)],
        *d50.snare_layers(),
        Layer(id="figure_snaring", img=dayone_poses.snaring(), when=SNARE, until=AWAY),
        *d2.figure_layers(AWAY, f"{d3.N1_JOBS}|{d4.N1_FAR}"),
        *d3.figure_layers(AWAY),
        *d4.figure_layers(AWAY),
        *d8.figure_layers(AWAY),
        *d11.figure_layers(AWAY),
        *d12.figure_layers(AWAY),
        *d25.figure_layers(),
        *d27.figure_layers(),
        *d29.figure_layers(),
        *d30.figure_layers(),
        *d31.figure_layers(),
        *d33.figure_layers(),
        *d36.figure_layers(),
        *d38.figure_layers(),
        *d39.figure_layers(),
        *d44.figure_layers(),
        *d45.figure_layers(),
        *d50.figure_layers(),
        *d51.figure_layers(),
        *d52.figure_layers(),
        *d53.figure_layers(),
        *d4.creature_layers(),
        *d4.fog_layers(walls),
        *d22.fog_layers(walls),
        Layer(id="smoke_plume", img=world.smoke_plume(ImageChops.lighter(walls, rack().getchannel("A"))), when=SMOKING),
    ]


def light_layers() -> list[Layer]:
    """The lights over everything, then the ash in the air."""
    return [
        Layer(id="firelight", flicker=FLICKER, sound="fire", img=firelight(0.55), when="project:strike_fire", blend="screen", ungraded=True),
        Layer(id="firelight_fireback", flicker=FLICKER, img=firelight(0.25), when="project:build_fireback", blend="screen", ungraded=True),
        Layer(id="firelight_dusk", flicker=FLICKER, sound="evening", img=firelight(0.7), when="end:showing", until="feature:morning", blend="screen", ungraded=True),
        *day_lights(),
        Layer(id="ridge_light", img=night.ridge_light((W, H), RIDGE), when="end:showing", until="feature:morning", blend="screen"),
        Layer(id="ash", img=specks(420, (196, 188, 176), SEED), when="always"),
    ]


def write_layers(rng: random.Random) -> list[Entry]:
    OUT.mkdir(parents=True, exist_ok=True)
    out: list[Entry] = []
    bottoms: dict[str, int] = {}
    for layer in layers(rng):
        img = bake(layer)
        box = img.getchannel("A").getbbox() or (0, 0, 1, 1)
        if layer["id"].startswith("figure_") and box[1] < LOWEST_HEAD:
            raise ValueError(f"{layer['id']} reaches y={box[1]}, above the story strip's clearance (y={LOWEST_HEAD})")
        name = f"{layer['id']}.png"
        img.crop(box).save(OUT / name, optimize=True)
        # The content hash makes a changed layer a new URL, so no cached copy of the old art is ever reused.
        src = f"{name}?h={hashlib.sha256((OUT / name).read_bytes()).hexdigest()[:12]}"
        entry = Entry(id=layer["id"], src=src, x=box[0], y=box[1], when=layer["when"])
        if "until" in layer and layer["until"]:
            entry["until"] = layer["until"]
        if "blend" in layer and layer["blend"]:
            entry["blend"] = layer["blend"]
        if "ungraded" in layer and layer["ungraded"]:
            entry["ungraded"] = True
        if layer.get("front"):
            entry["front"] = True
        if "flicker" in layer and layer["flicker"]:
            entry["flicker"] = layer["flicker"]
        if "sound" in layer:
            entry["sound"] = layer["sound"]
        if layer.get("open_fire"):
            entry["open_fire"] = True
        bottoms[layer["id"]] = box[3]
        out.append(entry)
    return depth.arrange(out, bottoms)


def main() -> None:
    rng = random.Random(SEED)
    entries = write_layers(rng)
    check_conditions(entries)
    check_depth(entries)
    check_footing(entries)
    check_builds(entries)
    check_crowd(entries)
    write_manifest(entries)
    write_previews(entries)
    total = sum(p.stat().st_size for p in OUT.iterdir())
    print(f"scene layers={len(entries)} size={W}x{H} bytes={total} out={OUT}")


if __name__ == "__main__":
    main()
