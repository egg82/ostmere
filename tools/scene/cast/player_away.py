"""The player away from the camp fire: while the hands run a card whose work is done anywhere but at the fire, tapped or on
its mix turn, the player's idle poses there give way. A card with a pose of its own shows it; one without leaves the player
undrawn while it runs, as a trip does (frame/trips.py), never seated at the fire. app/tests/scene/test_scene_player_away.py
holds AWAY to the content: exactly the hands cards whose `site` is not one of AT_FIRE."""
from __future__ import annotations

from collections.abc import Iterable

from frame import trips
from frame.output import Layer

AT_FIRE: frozenset[str] = frozenset({"fire_lit", "ring", "fireback", "stool", "stew_pot", "pot_shelf_3"})
"""The site layers that are the camp fire and what stands at it: a card worked at one keeps the player seated there."""

IDLE: tuple[str, ...] = ("figure_by_fire", "figure_on_stool", "figure_by_fire_stool_away")
"""The player's idle poses at the fire (cast/player_layers.py)."""

AWAY: tuple[str, ...] = (
    "stand_up", "look_around", "search_coat", "gather_wood", "scavenge", "woodcutting", "forage", "rest", "clear_spot",
    "look_out", "set_snare", "look_over_camp", "build_lean_to", "build_larder", "build_smoke_rack", "take_stock",
    "weave_wattle", "screen_fire", "build_shelter", "build_woodstack", "raised_bed", "walk_ridge", "walk_edge",
    "field_track", "track_end", "dig_clay", "larder_floor", "rack_roof", "wood_stack", "clay_hearth", "watch_fire",
    "make_bay", "woodshed", "hand_on_stone", "hearth_stones", "make_bay2", "hunt_wolf", "make_spear", "poultice",
    "gather_moss", "pelt_bedding", "give_pelt", "sew_wraps", "palisade", "cut_stakes", "twist_cord", "hide_flaps", "pick_fungus",
    "clear_roofs", "gap_fire", "set_snare_4", "peg_flaps", "make_hut", "arm_n2", "arm_n7", "keep_vigil", "dig_cellar",
    "hunt_bear", "tallow_lamps", "stone_ring", "spar", "pull_beams", "hall", "reap", "cover_beds", "hunt_deer",
    "mark_road", "shovel_road", "cut_road", "hall_hearth", "try_stone", "warm_beds", "cut_steps", "smoke_hole",
    "dig_beam", "reset_snares", "take_child", "cut_over", "sit_road_end", "walk_ashwood", "fog_fish", "wash_meat",
    "post", "bind_book", "stir_air", "follow_marks", "show_fish", "go_wallow", "hunt_boar", "post_door", "dig_midden",
    "pull_wall", "steam_hole", "far_snares", "sit_names", "first_run", "run_cart", "walk_hill", "clear_track",
    "net_moths", "dust_line", "comb_pelts", "call_pack", "ward_gate", "jump_pack", "iron_latch", "waystation",
    "wake_ward", "post_roof", "drag_elk", "new_pins", "open_ward", "hill_stakes", "walk_marker", "lift", "wake_lift",
    "walk_seams", "bank_post", "dig_ore", "hang_torch", "lift_bell", "pit_cover", "jump_colony", "forge_pipe",
    "into_gallery", "trench", "dress_wound", "bind_forge", "iron_pins", "iron_gate", "carry_water", "walk_steam",
    "lamp_way", "go_in_alone", "deep_rope", "forge_hood", "walk_deep", "fire_shaft", "forge_iron", "iron_tyres",
    "try_hold", "ask_old_man", "bind_heat", "scriptorium", "hold_shut", "page_shelf", "warm_post", "carry_irons",
    "read_the_mark", "post_wall", "snare_line", "walk_the_line", "door_sacking", "mining_camp", "quarry",
    "go_to_elder", "camp_oven", "trade_warm", "light_camp", "dig_hall", "hang_cloths", "causeway", "read_pages",
    "mark_flats", "into_the_dig", "dig_ladder", "flats_poles", "far_end",
)
"""The hands cards worked away from the fire, by id, in the content's order."""


def step_away(layers: Iterable[Layer], away: Iterable[str] = AWAY) -> list[Layer]:
    """`layers` with each idle pose giving way while a card of `away` runs, tapped or mixed."""
    out = list(layers)
    gives_way = trips.away(tuple(away))
    for layer in out:
        if layer["id"] in IDLE:
            layer["until"] = "|".join(t for t in (layer.get("until"), *gives_way) if t)
    return out
