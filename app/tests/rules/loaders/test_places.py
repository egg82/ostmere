"""The world map's places (api/contract/town/map.txt, "MAP", acceptance 1 to 3), on fixtures/town/places.toml merged onto the opening
alone. Each refusal is the fixture edited to break it, beside the unedited control that loads."""
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from ashfall_app.api.world.map_models import PlaceInfo, Stamp, StampChange
from ashfall_app.api.models import Unlock, UnlockKind
from ashfall_app.api.service import Game
from ashfall_app.main import create_app
from ashfall_app.rules.schema import OPENING, load_opening
from ashfall_app.saves.ruleset import ruleset
from tests.shipped_ruleset import ShippedRuleset

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "town" / "places.toml"
TEXT = FIXTURE.read_text()
HAMLET_AT = "at = [2, -1]"
TOWER_LABEL = 'labelled_after = { unlock_kind = "feature", id = "m_bridge" }'
RIDGE_STAMPS = 'stamps = [{ kind = "range", after = { unlock_kind = "feature", id = "m_bridge" } }]'
BANNER_OVER = 'over = "m_hamlet"'
WOODS_REVEAL = 'reveal = { unlock_kind = "card", id = "m_scout" }'
WOODS_WALKS = 'walks = ["m_scout"]'


def edited(tmp_path: Path, *edits: tuple[str, str]) -> Path:
    text = TEXT
    for old, new in edits:
        assert text.count(old) == 1, f"anchor is not unique: {old!r}"
        text = text.replace(old, new)
    path = tmp_path / FIXTURE.name
    path.write_text(text)
    return path


def game_of(*chapters: Path) -> Game:
    o = load_opening(OPENING, chapters)
    return Game(o, replace(ruleset(o, "test", 1)))


def later(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "later.toml"
    path.write_text(f"version = 1\n{body}")
    return path


# ---------- 1: the fixture loads and is served ----------

def test_the_fixture_is_served_in_content_order_with_each_field():
    places = game_of(FIXTURE).content().places
    assert places == [
        PlaceInfo(place="m_hamlet", stamp=Stamp.VILLAGE, east=2, north=-1, reveal=Unlock(category=UnlockKind.FEATURE, id="m_road"),
                  label_key="m_p_hamlet", labelled_after=None, stamps=[], over=None, walks=[]),
        PlaceInfo(place="m_woods", stamp=Stamp.FOREST, east=-3, north=4, reveal=Unlock(category=UnlockKind.CARD, id="m_scout"),
                  label_key=None, labelled_after=None, stamps=[], over=None, walks=["m_scout"]),
        PlaceInfo(place="m_tower", stamp=Stamp.FORT, east=4, north=3, reveal=Unlock(category=UnlockKind.FEATURE, id="m_road"),
                  label_key="m_p_tower", labelled_after=Unlock(category=UnlockKind.FEATURE, id="m_bridge"), stamps=[], over=None, walks=[]),
        PlaceInfo(place="m_ridge", stamp=Stamp.MOUNTAIN, east=-5, north=-3, reveal=Unlock(category=UnlockKind.FEATURE, id="m_far"),
                  label_key="m_p_ridge", labelled_after=None,
                  stamps=[StampChange(kind=Stamp.RANGE, after=Unlock(category=UnlockKind.FEATURE, id="m_bridge"), cold=False)], over=None, walks=[]),
        PlaceInfo(place="m_banner", stamp=Stamp.FORT, east=2, north=-1, reveal=Unlock(category=UnlockKind.FEATURE, id="m_far"),
                  label_key=None, labelled_after=None, stamps=[], over="m_hamlet", walks=[]),
    ]


# ---------- 2: planted, each fails the load naming the place ----------

PLANTS = {
    "no reveal": ((WOODS_REVEAL + "\n", ""),),
    "a stamp outside the set": (('stamp = "forest"', 'stamp = "volcano"'),),
    "a reveal of kind offer": ((WOODS_REVEAL, 'reveal = { unlock_kind = "offer", id = "m_scout" }'),),
    "a reveal of an unknown feature": ((WOODS_REVEAL, 'reveal = { unlock_kind = "feature", id = "m_nowhere" }'),),
    "a reveal nothing unlocks": ((WOODS_REVEAL, 'reveal = { unlock_kind = "feature", id = "m_never" }'),
                                 ('[[features]]\nid = "m_road"\n', '[[features]]\nid = "m_road"\n\n[[features]]\nid = "m_never"\n')),
    "two places on one cell": (("at = [-3, 4]", HAMLET_AT),),
    "a place on the town's cell": (("at = [-3, 4]", "at = [0, 0]"),),
    "an at past the reach": (("at = [-3, 4]", "at = [-3, 9]"),),
    "a later stamp outside the set": ((RIDGE_STAMPS, RIDGE_STAMPS.replace("range", "volcano")),),
    "a later stamp unlocked by an offer": ((RIDGE_STAMPS, RIDGE_STAMPS.replace('"feature"', '"offer"')),),
    "a later stamp unlocked by an unknown feature": ((RIDGE_STAMPS, RIDGE_STAMPS.replace("m_bridge", "m_nowhere")),),
    "a later stamp unlocked by what nothing unlocks": ((RIDGE_STAMPS, RIDGE_STAMPS.replace("m_bridge", "m_never")),
                                                      ('[[features]]\nid = "m_road"\n', '[[features]]\nid = "m_road"\n\n[[features]]\nid = "m_never"\n')),
    "a label_key not in text": ((WOODS_REVEAL, WOODS_REVEAL + '\nlabel_key = "m_p_unwritten"'),),
    "a labelled_after of kind offer": ((TOWER_LABEL, 'labelled_after = { unlock_kind = "offer", id = "m_scout" }'),),
    "a labelled_after of an unknown feature": ((TOWER_LABEL, 'labelled_after = { unlock_kind = "feature", id = "m_nowhere" }'),),
    "a labelled_after nothing unlocks": ((TOWER_LABEL, 'labelled_after = { unlock_kind = "feature", id = "m_never" }'),
                                         ('[[features]]\nid = "m_road"\n', '[[features]]\nid = "m_road"\n\n[[features]]\nid = "m_never"\n')),
    "a labelled_after with no label_key": (('label_key = "m_p_tower"\n', ""),),
    "an over naming no place": ((BANNER_OVER, 'over = "m_nowhere"'),),
    "an over on another cell": ((BANNER_OVER, 'over = "m_woods"'),),
    "an over naming a place that is itself over": ((BANNER_OVER, 'over = "m_banner"'),),
    "two places over one": ((BANNER_OVER, BANNER_OVER + '\n[[places]]\nid = "m_flag"\nstamp = "tree"\nat = [2, -1]\n'
                            'reveal = { unlock_kind = "feature", id = "m_far" }\nover = "m_hamlet"'),),
    "a shared cell without over": ((BANNER_OVER + "\n", ""),),
    "a walk that is no card": ((WOODS_WALKS, 'walks = ["m_nowhere"]'),),
    "a walk listed by two places": ((RIDGE_STAMPS, RIDGE_STAMPS + "\n" + WOODS_WALKS),),
}
NAMED = {"a later stamp outside the set": "stamps", "a later stamp unlocked by an offer": "place m_ridge",
         "a later stamp unlocked by an unknown feature": "place m_ridge", "a later stamp unlocked by what nothing unlocks": "place m_ridge",
         "no reveal": "reveal", "a stamp outside the set": "stamp", "a labelled_after of kind offer": "place m_tower",
         "a labelled_after of an unknown feature": "place m_tower", "a labelled_after nothing unlocks": "place m_tower",
         "a labelled_after with no label_key": "place m_tower", "an over naming no place": "place m_banner",
         "an over on another cell": "place m_banner", "an over naming a place that is itself over": "place m_banner",
         "two places over one": "place m_flag", "a shared cell without over": "place m_banner",
         "a walk listed by two places": "place m_ridge"}


@pytest.mark.parametrize("plant", PLANTS)
def test_each_plant_fails_the_load_naming_the_place(tmp_path: Path, plant: str):
    with pytest.raises(ValueError) as e:
        load_opening(OPENING, (edited(tmp_path, *PLANTS[plant]),))
    assert NAMED.get(plant, "place m_woods") in str(e.value), str(e.value)


def test_two_places_on_one_cell_across_two_chapters_fail_naming_both(tmp_path: Path):
    second = later(tmp_path, '[[places]]\nid = "m_ford"\nstamp = "crossing"\n' + HAMLET_AT
                   + '\nreveal = { unlock_kind = "feature", id = "m_road" }\n')
    with pytest.raises(ValueError) as e:
        load_opening(OPENING, (FIXTURE, second))
    assert "place m_ford" in str(e.value) and "place m_hamlet" in str(e.value), str(e.value)


def test_a_reveal_by_a_journal_entry_loads(tmp_path: Path):
    second = later(tmp_path, '[[entries]]\nid = "m_page"\ntitle_key = "m_page_title"\nsection = "places"\nhand = "ink"\nrunners = []\n'
                   '[[notes]]\nid = "m_page_note"\nentry = "m_page"\ngate = { test = "after_time", value = 5 }\n'
                   '[[places]]\nid = "m_ford"\nstamp = "crossing"\nat = [1, 1]\nreveal = { unlock_kind = "entry", id = "m_page" }\n'
                   '[text]\nm_page_title = "A page"\nm_page_note = "A ford."\n')
    assert [p.id for p in load_opening(OPENING, (FIXTURE, second)).places] == ["m_hamlet", "m_woods", "m_tower", "m_ridge", "m_banner", "m_ford"]


# ---------- 2b: a later chapter's stamp on an earlier chapter's place ----------

LATE_CHAPTER = ('end_feature = "m_late"\n[[features]]\nid = "m_late"\n'
                '[[triggers]]\nid = "m_late_on"\nwhen = {{ test = "after_time", value = 400 }}\n'
                'outcome = {{ unlocks = [{{ unlock_kind = "feature", id = "m_late" }}] }}\n'
                '[place_stamps]\n{row}\n')
LATE_ROW = 'm_hamlet = [{ kind = "city", after = { unlock_kind = "feature", id = "m_late" } }]'


def late_chapter(tmp_path: Path, row: str = LATE_ROW) -> Path:
    return later(tmp_path, LATE_CHAPTER.format(row=row))


def test_a_later_chapters_stamp_is_served_on_the_earlier_chapters_place(tmp_path: Path):
    places = {p.place: p for p in game_of(FIXTURE, late_chapter(tmp_path)).content().places}
    assert places["m_hamlet"].stamps == [StampChange(kind=Stamp.CITY, after=Unlock(category=UnlockKind.FEATURE, id="m_late"), cold=False)]
    assert places["m_hamlet"].stamp == Stamp.VILLAGE and places["m_ridge"].stamps[0].kind == Stamp.RANGE


def test_a_later_stamp_follows_the_place_s_own_in_chapter_order(tmp_path: Path):
    both = late_chapter(tmp_path, 'm_ridge = [{ kind = "mountain", after = { unlock_kind = "feature", id = "m_late" } }]')
    ridge = next(p for p in game_of(FIXTURE, both).content().places if p.place == "m_ridge")
    assert [(s.kind, s.after.id) for s in ridge.stamps] == [(Stamp.RANGE, "m_bridge"), (Stamp.MOUNTAIN, "m_late")]


LATE_PLANTS = {
    "a row for an unknown place": ('m_nowhere = [{ kind = "city", after = { unlock_kind = "feature", id = "m_late" } }]', "place_stamps: unknown places ['m_nowhere']"),
    "a row of an unknown kind": (LATE_ROW.replace("city", "volcano"), "place_stamps.m_hamlet.0.kind"),
    "a row after an unknown unlock": (LATE_ROW.replace("m_late", "m_nowhere"), "place m_hamlet"),
}


@pytest.mark.parametrize("plant", LATE_PLANTS)
def test_each_bad_later_stamp_fails_the_load_naming_the_key(tmp_path: Path, plant: str):
    row, key = LATE_PLANTS[plant]
    with pytest.raises(ValueError) as e:
        load_opening(OPENING, (FIXTURE, late_chapter(tmp_path, row)))
    assert key in str(e.value), str(e.value)


def test_a_later_chapters_walk_follows_the_place_s_own(tmp_path: Path):
    scout = 'version = 1\n[[cards]]\nid = "m_scout_far"\npresentation = "action"\nlabel_key = "m_c_scout"\nupside_key = "t_up_far"\nwork_s = 60\n'
    row = later(tmp_path, scout[len("version = 1\n"):] + '[place_walks]\nm_woods = ["m_scout_far"]\n[text]\nt_up_far = "what it is for"\n')
    woods = next(p for p in game_of(FIXTURE, row).content().places if p.place == "m_woods")
    assert woods.walks == ["m_scout", "m_scout_far"]


def test_a_later_walk_for_an_unknown_place_fails_the_load_naming_the_key(tmp_path: Path):
    with pytest.raises(ValueError) as e:
        load_opening(OPENING, (FIXTURE, later(tmp_path, '[place_walks]\nm_nowhere = ["m_scout"]\n')))
    assert "place_walks: unknown places ['m_nowhere']" in str(e.value), str(e.value)


# ---------- 3: the shipped content's places ----------

def test_the_shipped_content_serves_its_places_in_content_order(shipped_ruleset: ShippedRuleset):
    places = shipped_ruleset.make_game(shipped_ruleset.opening, shipped_ruleset.rs).content().places
    assert [(p.place, p.stamp, p.reveal.id, p.label_key) for p in places] == [
        ("p_ridge", Stamp.MOUNTAIN, "walk_ridge", "place_ridge"), ("p_warm_stream", Stamp.CROSSING, "dig_clay", "place_warm_stream"),
        ("p_scrub", Stamp.TREE, "hunt_wolf", "place_scrub"), ("p_old_road", Stamp.CROSSING, "mark_road", "place_old_road"),
        ("p_far_hills", Stamp.RANGE, "r2_open", None),
        ("p_ashwood", Stamp.FOREST, "ashwood", "place_ashwood"), ("p_square_hill", Stamp.HILL_VILLAGE, "square_hill_seen", None),
        ("p_warm_patch", Stamp.FORT, "post_shown", "place_warm_patch"), ("p_far_snares", Stamp.TREE, "far_snares", "place_far_snares"),
        ("p_track", Stamp.CROSSING, "clear_track", "place_track"), ("p_house", Stamp.FORT, "hill_walked", "place_house"),
        *((p, Stamp.VILLAGE, "house_woken", None) for p in ("p_mark_ridge", "p_mark_west", "p_ring_north", "p_ring_east",
                                                             "p_ring_south", "p_ring_west")),
        ("p_marker_hill", Stamp.CROSSING, "marker_found", "place_marker_hill"),
        ("p_far_steam", Stamp.MOUNTAIN, "far_steam_found", None),
        ("p_galleries", Stamp.MOUNTAIN, "walk_seams", "place_galleries"),
        ("p_mining_camp", Stamp.FORT, "camp_built", "place_mining_camp"),
        ("p_causeway", Stamp.CROSSING, "far_side", "place_causeway")]
    over = {p.place: (p.over, p.labelled_after.id if p.labelled_after else None) for p in places if p.over or p.labelled_after}
    assert over == {"p_house": ("p_square_hill", "house_found"), "p_mark_ridge": ("p_ridge", None)}
    later_stamps = {p.place: [(c.kind, c.after.id, c.cold) for c in p.stamps] for p in places if p.stamps}
    assert later_stamps == {"p_house": [(Stamp.STRONGHOLD, "lift_woken", False)],
                            "p_warm_patch": [(Stamp.FORT, "post_cold", True)]}
    town = shipped_ruleset.make_game(shipped_ruleset.opening, shipped_ruleset.rs).content().town_stamps
    assert [(c.kind, c.after.id, c.cold) for c in town] == [(Stamp.ABBEY, "script_read", False)]
    walks = {p.place: p.walks for p in places if p.walks}
    assert walks == {"p_ridge": ["walk_ridge", "take_child"],
                     "p_warm_stream": ["dig_clay", "hunt_deer", "cut_steps", "fog_fish", "show_fish", "steam_hole"],
                     "p_scrub": ["hunt_wolf", "hunt_bear"],
                     "p_old_road": ["mark_road", "shovel_road", "cut_road", "cut_over", "sit_road_end"],
                     "p_warm_patch": ["follow_marks", "go_wallow", "post", "hunt_boar", "post_door", "first_run", "run_cart",
                                      "net_moths", "dust_line", "post_roof", "bank_post", "warm_post", "carry_irons", "post_wall"],
                     "p_far_snares": ["far_snares"], "p_track": ["clear_track", "drag_elk"],
                     "p_ashwood": ["walk_ashwood"], "p_square_hill": ["walk_hill", "waystation", "wake_ward", "hill_stakes"],
                     "p_house": ["open_ward", "lift", "wake_lift", "lift_bell", "pit_cover"],
                     "p_marker_hill": ["walk_marker"], "p_far_steam": ["walk_steam"],
                     "p_galleries": ["walk_seams", "dig_ore", "hang_torch", "into_gallery", "lamp_way", "go_in_alone", "deep_rope",
                                     "walk_deep", "fire_shaft"],
                     "p_mining_camp": ["quarry", "go_to_elder", "camp_oven", "trade_warm", "light_camp", "hang_cloths"]}


def test_the_spec_names_the_maps_components():
    schemas: dict[str, Any] = create_app().openapi()["components"]["schemas"]
    assert {"PlaceInfo", "Stamp"} <= set(schemas)
    assert schemas["Content"]["properties"]["places"]["items"] == {"$ref": "#/components/schemas/PlaceInfo"}
