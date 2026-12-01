"""The scene's depth: which layers the page sorts by their ground contact, and the `base` each carries.

The page draws layers in manifest order, except that layers with a `base` (the y of the art's ground contact) are
re-sorted among themselves by it, so a figure whose feet are above a prop's foot stands behind it. Three bands, in
this order: FLAT ground (no base, always underneath), the sorted layers (figures and everything standing), and
the overlays (lights, fog, smoke, ash; no base, always on top). A layer that is part of another's art (a roof's ash,
a pelt in a bay, a build's ghost) takes the larger of its own bottom and its parent's base, so the sort keeps it
above the parent it was drawn on. The haze over the low ground (the rim's, each fog band, each column of steam) is
sorted too, each at the row it lies on, so a figure out there is behind the haze nearer than its feet.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import TYPE_CHECKING

from day_one.dayone_world import FOG_BANDS, STEAM, fog_ground, steam_ground
from draw.place import LIP

if TYPE_CHECKING:
    from frame.output import Entry, Layer

FLAT = frozenset({
    "ruin", "ridge_shape", "ridge_bare", "track", "dead_field", "frost", "cairns_1",
    "cairns_2", "cairns_3", "kill", "wolf_prints", "ring_prints", "ridge_shapes", "road_smoke",
    "cleared", "crack_glow", "warm_glow", "warm_glow_5", "warm_glow_6", "warm_glow_7", "warm_glow_12", "warm_glow_14",
    "prints", "ring", "fire_laid",
    "clay_hearth_1", "clay_hearth_2", "clay_hearth_3", "hearth_stones_1", "hearth_stones_2", "hearth_stones_3",
    "larder_floor_1", "larder_floor_2", "larder_floor_3", "raised_bed_1",
    "raised_bed_2", "raised_bed_3", "turned_1", "turned_2", "turned_3", "turned_pelt", "ashed_1", "ashed_2",
    "ashed_3", "pelt_pegged_1", "pelt_pegged_2", "gap_ring", "gap_ring_ghost", "watch_ring", "watch_ring_ghost",
    "cellar_1", "cellar_2", "cellar_3", "cellar_4", "road_1", "road_2", "road_3", "road_4", "road_over_1", "road_over_2",
    "road_cloths", "yard_tracks", "horizon_steam", "horizon_lid", "stars_37", "stars_42", "pipe_trench", *(f"pipe_{n}" for n in range(1, 11)),
    "yard_crack", "yard_seam", "dig_1", "dig_2", "dig_3", "dig_stepped", "dig_ladder",
    "causeway_1", "causeway_2", "causeway_3",
})
"""Lie on the ground or are the backdrop: drawn first, in manifest order, under everything that stands."""

OVERLAY = frozenset({"fog_dense", "fog_haze", "fog_still", "fog_still_3", "ash_drift", "smoke_plume", "wood_steam", "ash", "ridge_light",
                     "wasp_window"})
"""Not things in the scene (an ungraded layer with a blend, a light, is one too), and the wasp, a speck that must lie over
the lit window it sits in: drawn last, in manifest order."""


def unplaced_glows(entries: Sequence[Entry | Layer]) -> list[str]:
    """Blended layers the page grades (`blend` without `ungraded`) named in neither FLAT nor OVERLAY. Such a glow is
    either in the ground, under what stands, or over the whole scene, and nothing in the layer says which."""
    return sorted(e["id"] for e in entries if e.get("blend") and not e.get("ungraded") and e["id"] not in FLAT | OVERLAY)

BASE_OVERRIDE: Mapping[str, int] = {
    "figure_lying_apart": 204, "vigil_body": 204, "rim_haze": int(LIP), "wolf_gap": int(LIP) + 1,
    "figure_n2_shovels_the_hall_roof": 223, "cat_ridge": 223, "owl_ridge": 223,
    **{f"valley_fog_{i + 1}": fog_ground(band) for i, band in enumerate(FOG_BANDS)},
    **{f"stream_steam_{i + 1}": steam_ground(spot) for i, spot in enumerate(STEAM)},
}
"""Layers whose depth is not their lowest pixel: a body lying by the larder stays in front of it (the larder's base);
the haze rising at the rim lies at the camp floor's lip, in front of everything out on the low ground, and the wolves in
the gap stand on the rim in front of it; a man, a cat and an owl up on the hall's roof are in front of the hall (its base 222); each band of fog
and column of steam lies where it touches the low ground, not where its blur ends, so a figure on the track is behind
the haze nearer than its feet and in front of the haze beyond them."""

PART_OF: Mapping[str, str] = {
    "damp_wood_2": "damp_wood_1", "damp_wood_3": "damp_wood_1", "dry_wood_2": "dry_wood_1", "stones_2": "stones_1",
    "stones_3": "stones_1", "rack": "wood_drying", "rack_roof_2": "rack_roof_1", "roof_ash_rack_roof": "rack_roof_2",
    "roof_ash_bay": "bay", "roof_ash_bay2": "bay2", "roof_ash_lean_to": "lean_to", "roof_ash_n1_shelter": "n1_shelter",
    "roof_ash_woodshed": "woodshed_1", "woodshed_2": "woodshed_1", "woodshed_3": "woodshed_1",
    "pelt_in_bay_1": "bay", "pelt_in_bay_2": "bay2", "pelt_in_bay_3": "lean_to", "spear_leaning": "n1_shelter",
    "lean_to_ghost": "lean_to", "larder_ghost": "larder", "smoke_rack_ghost": "smoke_rack",
    "n1_shelter_ghost": "n1_shelter", "woodstack_ghost": "woodstack", "bay_ghost": "bay", "bay2_ghost": "bay2",
    "hut_ghost": "hut", "meat_on_rack": "smoke_rack", "meat_on_rack_again": "smoke_rack", "racks_film": "smoke_rack", "fungus_birch": "birch_log",
    "fungus_torn": "birch_log", "claw_marks": "birch_log", "birch_stump": "birch_log", "pyre_flames": "pyre",
    "lamp_1": "palisade_9", "lamp_2": "palisade_9", "lamps_lit": "palisade_9", "gap_laid": "gap_ring", "gap_lit": "gap_ring",
    "watch_laid": "watch_ring", "watch_lit": "watch_ring", "clay_hearth_2_front": "clay_hearth_1_front",
    "clay_hearth_3_front": "clay_hearth_2_front", "hide_flaps_1": "bay", "hide_flaps_2": "bay2", "hall_hearth": "hall_4", "roof_ash_hall": "hall_4", "larder_bar": "hall_4", "larder_latch": "hall_4",
    "hall_smoke": "hall_hearth", "watch_banked": "watch_ring", "gap_banked": "gap_ring",
    **{f"beds_frost_{n}": f"beds_{n}" for n in (1, 2, 3)}, "forge_coals": "forge_pit",
}
"""Layers drawn as part of another layer's art, to the layer they belong to."""


def is_overlay(entry: Entry) -> bool:
    return entry["id"] in OVERLAY or bool(entry.get("blend"))


def arrange(entries: Sequence[Entry], bottoms: Mapping[str, int]) -> list[Entry]:
    """The entries in band order (flat, sorted, overlay), each sorted one with its `base`; `bottoms` is each layer's
    lowest drawn pixel. Order inside a band is the manifest's own."""
    ids = {e["id"] for e in entries}
    stale = (FLAT | OVERLAY | BASE_OVERRIDE.keys() | PART_OF.keys() | set(PART_OF.values())) - ids
    if stale:
        raise ValueError(f"depth names layers the scene no longer has: {sorted(stale)}")
    if loose := unplaced_glows(entries):
        raise ValueError(f"graded glows named in neither depth.FLAT (in the ground) nor depth.OVERLAY: {loose}")
    flat = [e for e in entries if e["id"] in FLAT]
    over = [e for e in entries if is_overlay(e) and e["id"] not in FLAT]
    sorted_band = [e for e in entries if e["id"] not in FLAT and not is_overlay(e)]
    bases: dict[str, int] = {}

    def base_of(layer_id: str) -> int:
        if layer_id not in bases:
            parent = PART_OF.get(layer_id)
            own = BASE_OVERRIDE.get(layer_id, bottoms[layer_id])
            bases[layer_id] = max(own, base_of(parent)) if parent else own
        return bases[layer_id]

    for e in sorted_band:
        e["base"] = base_of(e["id"])
    return [*flat, *sorted_band, *over]


WALLS = frozenset({
    "fireback", "clay_hearth_1", "clay_hearth_2", "clay_hearth_3",
    "clay_hearth_1_front", "clay_hearth_2_front", "clay_hearth_3_front",
})
"""The stone and clay a figure cannot stand on: the fireback's mound and the hearth's courses, each stage of it."""

FEET = 6
"""Rows at the bottom of a figure's art that are its footing: a seat's legs or a standing figure's feet."""

PASSES = ("base", "ungraded", "front")
"""The page's passes, in the order it draws them (scene/manifest.ts passOf): each over everything before it."""


def pass_of(entry: Entry) -> str:
    return "front" if entry.get("front") else "ungraded" if entry.get("ungraded") else "base"


HELD_MISDRAWN: frozenset[tuple[str, str]] = frozenset()
"""Pairs misdrawn today that no single pass can fix, held so the check stays on for the rest: may only shrink."""


def misdrawn(entries: Sequence[Entry], overlap: Callable[[str, str], bool]) -> list[tuple[str, str]]:
    """Pairs (near, far) of `entries` (arranged, all shown at once) where the depth puts `near` in front of `far` but
    the page draws `far` over it where their pixels meet (`overlap`): an ungraded or front pass laid over something
    standing nearer. Flat ground is behind everything standing; lights and overlays are not things and are skipped."""
    order = draw_order(entries)
    drawn = {e["id"]: (PASSES.index(pass_of(e)), i) for i, e in enumerate(order)}
    things = [e for e in order if not is_overlay(e)]
    deep = {e["id"]: (1, e["base"], drawn[e["id"]][1]) if "base" in e else (0, 0, drawn[e["id"]][1]) for e in things}
    return [(a["id"], b["id"]) for a in things for b in things
            if deep[a["id"]] > deep[b["id"]] and drawn[a["id"]] < drawn[b["id"]] and overlap(a["id"], b["id"])]


def draw_order(entries: Sequence[Entry]) -> list[Entry]:
    """The order the page draws in: layers with a `base` re-sorted by it (ties keep manifest order), each into a
    slot a based layer held, so layers without a base never move. The page's own rule (scene/manifest.ts)."""
    slots = [i for i, e in enumerate(entries) if "base" in e]
    ranked = sorted((entries[i] for i in slots), key=lambda e: e.get("base", 0))
    out = list(entries)
    for slot, entry in zip(slots, ranked):
        out[slot] = entry
    return out


def on_walls(entries: Sequence[Entry], footing_overlap: Callable[[str, str], bool]) -> list[tuple[str, str]]:
    """Pairs (figure, wall) of `entries` (arranged, all shown at once) where the figure's footing (`footing_overlap`:
    its `FEET` bottom rows meet the wall's pixels) lies on a wall it is in front of: one that lies on the ground, or
    one whose base is no lower than the figure's. A figure behind a wall has its feet hidden by it, which is fine."""
    walls = [e for e in entries if e["id"] in WALLS]
    return [(f["id"], w["id"]) for f in entries if f["id"].startswith("figure_") for w in walls
            if w.get("base", -1) <= f.get("base", 0) and footing_overlap(f["id"], w["id"])]


def fire_on_walls(entries: Sequence[Entry], overlap: Callable[[str, str], bool]) -> list[tuple[str, str]]:
    """Pairs (fire, wall) of `entries` (arranged, all shown at once) whose pixels meet: a layer authored `open_fire`
    (a fire that stands on open ground, never on the hearth or the fireback) laid over the stone or clay of the camp
    fire's wall, whichever of the two the page draws on top."""
    walls = [e["id"] for e in entries if e["id"] in WALLS]
    return [(f["id"], w) for f in entries if f.get("open_fire") for w in walls if overlap(f["id"], w)]


def missing_walls(entries: Sequence[Entry]) -> list[str]:
    """Names in `WALLS` that no layer of the whole scene (`entries`, every stage) has, and `open_fire` when no layer
    carries it: a stale table or an unset flag checks nothing."""
    gone = sorted(WALLS - {e["id"] for e in entries})
    return gone if any(e.get("open_fire") for e in entries) else [*gone, "open_fire"]
