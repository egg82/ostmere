"""Town cards (ashfall_app/rules/expand/town.py): one definition expands to a card per lane at the merge. The rules digest
is the proof that an expansion changed nothing it should not."""
from pathlib import Path

import pytest

from ashfall_app.engine import rules_digest
from ashfall_app.rules.expand.convert import build_rules
from ashfall_app.rules.schema import IN_WRITING, Opening, load_opening, merge_chapters
from ashfall_app.rules.expand.town import TownCardEntry, undeclared_lanes
from tests.rules.play.playthrough import opening

GATHERED = ["forage", "gather", "cut", "scavenge"]
ENTRY = ('version = 1\n\n[[town_cards]]\nid = "{lane}_%s"\nlanes = ["n2"]\npresentation = "action"\nlabel_key = "c_forage"\n'
         'upside_key = "up_stool"\nwork_s = 5\nkinds = []\n')


def with_entry(shipped_opening: Opening, tmp_path: Path, name: str) -> Opening:
    """The shipped content with one town card entry for n2, `{lane}_<name>`, in a test chapter of its own merged after
    it: the whole content is checked with the expansion, and no shipped chapter is merged again."""
    path = tmp_path / "town.toml"
    path.write_text(ENTRY % name)
    return merge_chapters(shipped_opening, (path,))


@pytest.fixture(scope="module")
def dropped_lane() -> tuple[Opening, Opening, str, str, str]:
    """The cached shipped opening, the same without n3's gather card, and the digests of the rules built without the
    checks from each and from an unchanged copy, computed once."""
    o = opening()
    dropped = o.model_copy(update={"cards": [c for c in o.cards if c.id != "n3_gather"]})
    same = o.model_copy(update={"cards": list(o.cards)})
    return o, dropped, rules_digest(build_rules(o)), rules_digest(build_rules(dropped)), rules_digest(build_rules(same))


def test_an_unchanged_copy_has_the_shipped_digest(dropped_lane: tuple[Opening, Opening, str, str, str]):
    """The control for the dropped-lane test: the cards copied unchanged give the shipped digest, so a difference below
    is the drop's."""
    _, _, shipped, _, same = dropped_lane
    assert same == shipped


def test_an_expansion_that_drops_a_lane_changes_the_digest(dropped_lane: tuple[Opening, Opening, str, str, str]):
    """The planted expansion loses n3's gather card. The loader would refuse the content (a trigger joins that card), so
    the rules are built without the checks: the digest alone has to see it."""
    o, dropped, shipped, without, _ = dropped_lane
    assert len(dropped.cards) == len(o.cards) - 1
    assert without != shipped


def test_an_expansion_that_collides_with_an_id_fails_the_loader_naming_it(shipped_opening: Opening, tmp_path: Path):
    assert "n2_build_bay" in {c.id for c in shipped_opening.cards}
    with pytest.raises(ValueError, match="duplicate id n2_build_bay"):
        with_entry(shipped_opening, tmp_path, "build_bay")


def test_the_same_entry_under_a_new_id_loads(shipped_opening: Opening, tmp_path: Path):
    """The control: the collision is what fails above, not the entry."""
    assert "n2_test_bay" in {c.id for c in with_entry(shipped_opening, tmp_path, "test_bay").cards}

@pytest.fixture(scope="module")
def everything(shipped_opening: Opening) -> Opening:
    """Every chapter, those in writing too, loaded once: a lane a shipped entry names may be declared in
    a chapter still in writing, and expands there."""
    return merge_chapters(shipped_opening, tuple(IN_WRITING))


def test_every_lane_a_town_card_names_is_declared(everything: Opening):
    o = everything
    assert o.town_cards
    assert undeclared_lanes(o.town_cards, {x.id for x in o.lanes}) == []
    assert undeclared_lanes(o.town_cards, set()) == ["n1", "n10", "n11", "n12", "n13", "n14", "n15", "n2", "n23", "n24", "n25", "n26", "n27", "n28", "n3", "n31", "n32", "n33", "n4", "n43", "n44", "n5", "n6", "n7",
                                                                 "n8", "n9"]


def test_every_crew_has_a_kind_and_every_kind_a_card_names_is_a_crews(everything: Opening):
    """A crew takes cards by its kind, so a crew without one takes none and a mistyped kind reaches no crew."""
    crews = {x.id: x.kind for x in everything.lanes if x.pooled}
    assert crews and None not in crews.values()
    named = {k for tc in everything.town_cards for k in tc.kinds or ()}
    assert named == set(crews.values())


def test_a_crew_declared_after_a_card_takes_it(everything: Opening):
    """The hearth crew arrives three chapters after day two's weaving card, and holds it."""
    assert {"g_hearth_weave_wattle", "g_road_stakes"} <= {c.id for c in everything.cards}


def test_a_lane_gets_its_cards_together_in_the_entries_order():
    ids = [c.id for c in load_opening().cards]
    at = ids.index("n2_build_bay")
    assert ids[at + 1:at + 46] == ["n2_hang_cloths", "n2_keep_camp", "n2_light_camp", "n2_warm_post", "n2_go_down", "n2_fire_shaft", "n2_forge_iron", "n2_dress_wound", "n2_walk_steam", "n2_walk_seams", "n2_bank_post", "n2_dig_ore", "n2_hang_torch", "n2_walk_marker", "n2_clear_track", "n2_track", "n2_net_moths", "n2_dust_line", "n2_comb_pelts", "n2_run_cart", "n2_walk_hill", "n2_walk_ashwood", "n2_fog_fish", "n2_wash_meat", "n2_clear_road", "n2_pull_beams", "n2_reap", "n2_barley_stew", "n2_cover_beds",
                                   "n2_stack_cordwood", "n2_catch_broth", "n2_peg_flaps", "n2_stakes", "n2_cord", "n2_pick",
                                   "n2_fungus_stew", "n2_sew_wraps", "n2_build_windbreak", "n2_weave_wattle",
                                   *(f"n2_{g}" for g in GATHERED), "n2_dig_clay", "n2_stew"]
    assert ids[ids.index("n3_build_bay") + 1:][:42] == ["n3_hang_cloths", "n3_keep_camp", "n3_light_camp", "n3_warm_post", "n3_go_down", "n3_fire_shaft", "n3_forge_iron", "n3_dress_wound", "n3_walk_steam", "n3_walk_seams", "n3_bank_post", "n3_dig_ore", "n3_hang_torch", "n3_walk_marker", "n3_clear_track", "n3_track", "n3_net_moths", "n3_dust_line", "n3_comb_pelts", "n3_run_cart", "n3_walk_hill", "n3_walk_ashwood", "n3_fog_fish", "n3_wash_meat", "n3_clear_road", "n3_pull_beams", "n3_reap", "n3_barley_stew",
                                                        "n3_stack_cordwood", "n3_catch_broth", "n3_peg_flaps", "n3_cord",
                                                        "n3_pick", "n3_fungus_stew", "n3_clear_roofs", "n3_sew_wraps",
                                                        "n3_weave_wattle", "n3_forage", "n3_gather", "n3_scavenge",
                                                        "n3_dig_clay", "n3_stew"]


@pytest.mark.parametrize("fields, why", [
    ({"id": "forage"}, "needs {lane}"),
    ({"id": "{lane}_forage", "lane": "n2"}, "`lane` is not set"),
])
def test_an_entry_is_refused_without_a_pattern_or_with_a_lane(fields: dict[str, object], why: str):
    base = {"presentation": "action", "label_key": "c_forage", "work_s": 5, "lanes": ["n2"]}
    with pytest.raises(ValueError, match=why.replace("{", r"\{").replace("}", r"\}")):
        TownCardEntry.model_validate({**base, **fields})
