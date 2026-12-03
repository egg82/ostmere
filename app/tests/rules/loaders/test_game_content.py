"""The game contract's static content and the finished game's view, served: labels for every lane and skill, what
each skill level and Camp level pays, the first mix the page offers, the end feature and its lines, the fixed ui text,
and the card panel and Completed tab filled from the engine."""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ashfall_app.api.world.content_models import CardPresentation, Content
from ashfall_app.api.models import AtLeast, AtMost, StoreValue, View
from ashfall_app.api.service import Game
from ashfall_app.engine import new_save, units
from ashfall_app.main import create_app
from ashfall_app.rules.checks.text.ui_keys import UI_KEYS
from ashfall_app.rules.expand.camp_convert import camp_cap
from ashfall_app.rules.checks.text.name_checks import without_slots
from ashfall_app.rules.schema import (
    B7, CHAPTERS, DAY_EIGHTEEN, DAY_ELEVEN, DAY_FIFTEEN, DAY_FIVE, DAY_FOUR, DAY_NINETEEN, DAY_SIX, DAY_SIXTEEN, DAY_TWELVE,
    DAY_THIRTY, DAY_THIRTY_ONE, DAY_THIRTY_THREE, DAY_THIRTY_SIX, DAY_THIRTY_SEVEN, DAY_THIRTY_EIGHT, DAY_THIRTY_NINE, DAY_FORTY_THREE, DAY_FORTY_FOUR, DAY_TWENTY_FIVE, DAY_TWENTY_NINE, DAY_TWENTY_SEVEN, DAY_TWENTY_THREE, DAY_TWENTY_TWO,
    Opening,
)
from ashfall_app.rules.chapter_files import day
from tests.shipped_ruleset import ShippedRuleset
from tests.rules.play.playthrough import Player, opening, opening_rules

DAY_FORTY_FIVE = day("week_seven/day_forty_five")
DAY_FORTY_SIX = day("week_seven/day_forty_six")
DAY_FIFTY = day("week_eight/day_fifty")
DAY_FIFTY_ONE = day("week_eight/day_fifty_one")
DAY_FIFTY_TWO = day("week_eight/day_fifty_two")
DAY_FIFTY_THREE = day("week_eight/day_fifty_three")


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(create_app())


@pytest.fixture(scope="module")
def content(client: TestClient) -> Content:
    return Content.model_validate(client.get("/api/content").json())


@pytest.fixture(scope="module")
def game_wire(shipped_opening: Opening, shipped_ruleset: ShippedRuleset) -> Game:
    return shipped_ruleset.make_game(shipped_opening, shipped_ruleset.rs)


def shipped(always: list[str], *later: tuple[Path, list[str]]) -> list[str]:
    """A hand list of ids in content order that holds whether or not a chapter in writing ships: `always`, then each
    later chapter's ids while that chapter is in CHAPTERS."""
    return always + [i for chapter, ids in later if chapter in CHAPTERS for i in ids]


@pytest.fixture(scope="module")
def end_view(game_wire: Game, typical: Player) -> View:
    """The view the routes would serve for the typical route's (routes.py) finished save (api/service.py, as every
    Step's), built in setup: a view of the whole opening grows with every chapter shipped."""
    return game_wire.view(typical.save)


def test_every_lane_and_skill_has_a_label_that_is_text(content: Content):
    keys = {t.key: t.text for t in content.text_entries}
    assert [x.lane for x in content.lane_infos][:2] == ["hands", "rack"]   # the opening's; its chapters' follow
    assert [s.skill for s in content.skill_infos][:3] == ["scavenging", "woodcutting", "foraging"]
    for label in [*content.lane_infos, *content.skill_infos]:
        assert label.label_key in keys
    assert keys[content.lane_infos[0].label_key] == "Hands"


def test_each_skill_row_says_what_its_levels_pay(content: Content):
    keys = {t.key: t.text for t in content.text_entries}
    scavenging = next(s for s in content.skill_infos if s.skill == "scavenging")
    authored = next(s for s in opening().skills if s.id == "scavenging")
    assert [lv.level for lv in scavenging.levels] == [lv.level for lv in authored.levels][:len(scavenging.levels)]
    assert [lv.level for lv in scavenging.levels][:3] == [2, 3, 4]
    assert all(lv.pays_key in keys for s in content.skill_infos for lv in s.levels)
    top = len(opening().curve_items) + 1
    mixed = {"scavenging", "woodcutting", "foraging"}   # trained by hands cards: the mix drives them to the curve's top
    assert all(top in {lv.level for lv in s.levels} for s in content.skill_infos if s.skill in mixed)


def test_the_camp_bar_and_its_levels_are_served(content: Content):
    camp, authored = content.camp, opening().camp
    assert camp is not None and authored is not None and camp.store in {s.store for s in content.store_infos}
    assert [lv.at for lv in camp.camp_levels] == [units(lv.at_items) for lv in authored.levels]
    cap = next(s.cap for s in content.store_infos if s.store == camp.store)
    assert cap == units(camp_cap(authored)) and cap <= camp.camp_levels[-1].at


def test_each_camp_level_says_what_its_pays_names_and_what_lifts_it(content: Content):
    """CampLevel.names: a rate's runner and store, a cap's store, from the level's modifiers; none for a held level
    (its marker is "?"). lifted_by as authored."""
    camp, authored = content.camp, opening().camp
    assert camp is not None and authored is not None
    cards = {c.card for c in content.card_infos}
    stores = {s.store for s in content.store_infos}
    for served, lv in zip(camp.camp_levels, authored.levels, strict=True):
        assert served.lifted_by == lv.lifted_by
        want: set[tuple[str, str]] = set()
        for m in [] if lv.held else lv.modifiers:
            if m.target in ("rate", "work"):
                want.add(("card" if m.id in cards else "action", m.id))
            if m.target == "cap":
                want.add(("store", m.id))
            if m.store is not None:
                want.add(("store", m.store))
        got = {(u.category.value, u.id) for u in served.names}
        assert got == want and len(served.names) == len(got)
        assert all(i in cards or i in stores or k == "action" for k, i in got)
    assert any(lv.names for lv in camp.camp_levels) and any(lv.lifted_by for lv in camp.camp_levels)


def test_the_first_mix_offer_and_the_crafts_skill_needs(content: Content):
    infos = {c.card: c for c in content.card_infos}
    assert content.first_mix.card_ids == ["gather_wood", "scavenge"]
    assert all(infos[c].lane == "hands" for c in content.first_mix.card_ids)
    assert content.first_mix.feature in {f.feature for f in content.feature_infos}
    assert [(n.skill, n.level) for n in infos["make_stool"].skill_needs] == [("woodcutting", 2)]
    assert infos["make_stool"].presentation == CardPresentation.CRAFT and infos["ring_it"].skill_needs == []


def test_a_short_need_can_name_the_card_that_makes_it(content: Content):
    """StoreInfo.made_by, read off the content: a card's lump or flow (stones, roots, dry wood, both woods), a skill
    trained whose level pays a find (flint, from scavenging), a completion a find waits on (the nail), but not a find
    beside a card that makes the store (Woodcutting's stones); nothing for a store only a standing action fills
    (warmth)."""
    made = {s.store: s.made_by for s in content.store_infos}
    hill = [c for c in made["stones"] if c.endswith("walk_hill")]   # a town card's copies sit beside each lane's own cards
    assert hill == shipped([], (DAY_TWENTY_NINE, [*(f"{x}_walk_hill" for x in ("n1", "n2", "g_field", "n3", "n5", "n7", "n6",
                                                 "n10", "n12", "n8", "n9", "n13", "g_road", "n14", "n15", "n23")), "walk_hill"]))
    lanes = ("n1", "n2", "g_field", "n3", "n5", "n7", "n6", "n10", "n12", "n8", "n9", "n13", "g_road", "n14", "n15", "n23")
    assert [c for c in made["stones"] if c.endswith("walk_steam")] == shipped([], (DAY_THIRTY_NINE, [*(f"{x}_walk_steam" for x in lanes), "walk_steam"]))
    walks = ("walk_hill", "walk_steam")
    assert [c for c in made["stones"] if not c.endswith(walks)] == shipped(["scavenge", "n1_scavenge", "n2_scavenge", "g_field_scavenge"], (DAY_FIVE, ["n3_scavenge"]),
                                     (DAY_ELEVEN, ["n5_scavenge", "n7_scavenge", "n6_scavenge"]),
                                     (DAY_EIGHTEEN, ["n11_scavenge", "n10_scavenge", "n12_scavenge", "n8_scavenge", "n9_scavenge"]),
                                     (DAY_TWENTY_FIVE, ["pull_wall"]), (DAY_THIRTY_THREE, ["hill_stakes"]),
                                     (DAY_THIRTY_EIGHT, ["trench"]))
    assert made["roots"] == shipped(["forage", "n1_forage", "n2_forage", "g_field_forage"], (DAY_FIVE, ["n3_forage", "n4_forage", "g_hearth_forage"]),
                                    (DAY_ELEVEN, ["n5_forage", "n7_forage", "n6_forage"]),
                                    (DAY_EIGHTEEN, ["n11_forage", "n10_forage", "n12_forage", "n8_forage", "n9_forage"]),
                                    (DAY_TWENTY_TWO, ["n13_forage"]))
    assert made["dry_wood"] == shipped(["lay_to_dry"], (DAY_FIVE, ["hand_on_stone"]), (DAY_TWELVE, ["stone_ring"]),
                                      (DAY_SIXTEEN, ["take_child"]))
    assert made["damp_wood"] == shipped(["gather_wood", "woodcutting", "n1_gather", "n1_cut", "n2_gather", "n2_cut", "g_field_cut"],
                                        (DAY_FIVE, ["n3_gather"]),
                                        (DAY_ELEVEN, ["n5_gather", "n5_cut", "n7_gather", "n7_cut", "n6_gather", "n6_cut"]),
                                        (DAY_EIGHTEEN, ["n11_first_out", "n11_cut", "n10_cut", "n12_cut", "n8_cut", "n9_cut"]),
                                        (DAY_NINETEEN, ["n11_first_over"]))
    assert made["flint"] == shipped(["scavenge", "field_track"], (DAY_FIFTEEN, ["pull_beams"]), (DAY_SIXTEEN, ["shovel_road"]),
                                   (DAY_THIRTY, ["clear_track"]), (DAY_THIRTY_SEVEN, ["bank_post", "dig_ore"]), (DAY_FORTY_FOUR, ["fire_shaft"]),
                                   (DAY_FIFTY_ONE, ["quarry"]), (DAY_FIFTY_TWO, ["dig_hall"]))
    assert made["nails"] == ["scavenge"]
    assert made["warmth"] == []


def test_a_card_serves_the_stores_it_makes_and_takes(content: Content):
    """CardInfo.makes is the stores StoreInfo.made_by names the card for by its own lumps and flows, and takes is its
    inputs, costs and drains: laying wood to dry takes damp wood and makes dry wood; rest makes energy by a flow and
    takes nothing; the poultice takes its inputs and the store it drains."""
    infos = {c.card: c for c in content.card_infos}
    assert (infos["lay_to_dry"].makes, infos["lay_to_dry"].takes) == (["dry_wood"], ["damp_wood"])
    assert (infos["rest"].makes, infos["rest"].takes) == (["energy"], [])
    assert infos["poultice"].takes == ["clay", "roots", "hurt"]
    made = {s.store: s.made_by for s in content.store_infos}
    pairs = [(c.card, s) for c in content.card_infos for s in c.makes]
    assert len(pairs) > 50   # control: the comparison below runs over the whole content
    assert all(card in made[store] for card, store in pairs)
    assert all(i.store in c.takes for c in content.card_infos for i in c.inputs)


def test_step_needs_glows_order_offers_and_carried_things_are_served(content: Content):
    """ring_it waits on two clearings and strike_fire on the ring; the glow is on the first card, the strike, day two's stool, day three's and each later chapter's that ships;
    the roots order is offered once eating has started; the book is a thing carried; the Camp's last level is held."""
    infos = {c.card: c for c in content.card_infos}
    assert [(n.card, n.count) for n in infos["ring_it"].step_needs] == [("clear_spot", 2)]
    assert [(n.card, n.count) for n in infos["strike_fire"].step_needs] == [("ring_it", 1)]
    assert [c.card for c in content.card_infos if c.glows] == shipped(
        ["stand_up", "strike_fire", "give_stool", "walk_edge", "track_end", "bank_hearth"],
        (DAY_FOUR, ["sit_up_5"]), (DAY_FIVE, ["hand_on_stone"]), (B7, ["bank_fire_6", "b7_stand"]), (DAY_SIX, ["sit_fire_7"]), (DAY_ELEVEN, ["keep_vigil"]),
        (DAY_TWELVE, ["sit_last_night"]), (DAY_SIXTEEN, ["try_stone"]), (DAY_NINETEEN, ["sit_road_end"]),
        (DAY_TWENTY_THREE, ["go_wallow"]), (DAY_TWENTY_FIVE, ["post_door"]), (DAY_TWENTY_SEVEN, ["sit_names"]), (DAY_TWENTY_NINE, ["first_run"]),
        (DAY_THIRTY, ["call_pack"]), (DAY_THIRTY_ONE, ["wake_ward"]), (DAY_THIRTY_THREE, ["open_ward"]), (DAY_THIRTY_SIX, ["wake_lift"]),
        (DAY_THIRTY_EIGHT, ["into_gallery"]), (DAY_THIRTY_NINE, ["bind_forge"]), (DAY_FORTY_THREE, ["go_in_alone"]), (DAY_FORTY_FOUR, ["ask_old_man"]), (DAY_FORTY_FIVE, ["hold_shut"]), (DAY_FORTY_SIX, ["read_the_mark"]), (DAY_FIFTY, ["walk_the_line"]), (DAY_FIFTY_ONE, ["go_to_elder"]), (DAY_FIFTY_TWO, ["into_the_dig"]), (DAY_FIFTY_THREE, ["far_end"]))
    roots = next(c for c in content.order_cards if c.store == "roots")
    assert roots.offered_after is not None and (roots.offered_after.category, roots.offered_after.id) == ("action", "eating")
    assert next(c for c in content.order_cards if c.store == "dry_wood").offered_after is None
    assert [f.feature for f in content.feature_infos if f.label_key] == shipped(
        ["book", "t_rats_drift", "posts_fire", "margin_watch", "posts_deep", "lookout", "watch_fed", "skin_post", "t_pack_step"],
        (DAY_ELEVEN, ["door_gate", "ditch_dug"]),
        (DAY_TWELVE, ["spoil_ring", "shaft_bound", "meat_below", "rack_kept", "crows_off", "crows_kept"]),
        (DAY_FIFTEEN, ["rack_sunned"]), (DAY_SIXTEEN, ["t_pack_clear"]), (DAY_TWENTY_TWO, ["t_still_step"]),
        (DAY_TWENTY_FIVE, ["t_boar_sounders"]), (DAY_THIRTY, ["t_mourner_step"]),
        (DAY_THIRTY_SEVEN, ["t_crawler_step"]), (DAY_THIRTY_EIGHT, ["spellcraft_16_torch"]), (DAY_FIFTY_TWO, ["t_v8"]))
    authored = opening().camp
    assert content.camp is not None and authored is not None
    assert [lv.held for lv in content.camp.camp_levels] == [lv.held for lv in authored.levels]
    assert content.camp.camp_levels[-1].held and not any(lv.held for lv in content.camp.camp_levels[:2])


def test_the_fixed_ui_text_is_served_and_has_no_digit(content: Content):
    keys = {t.key: t.text for t in content.text_entries}
    assert set(UI_KEYS) <= set(keys) and len(UI_KEYS) > 15
    assert all(not any(c.isdigit() for c in without_slots(t)) for t in keys.values())
    assert len(keys["ui.mix.default"]) in range(1, 41)
    assert content.order_cards and all(
        isinstance(c.when, (AtMost, AtLeast)) and isinstance(c.when.watched, StoreValue) and c.when.watched.store == c.store
        for c in content.order_cards)
    assert keys["ui.rule.chip"] == "While {chip}" and keys["ui.hands.while_chip"] == "while {chip}"


def test_the_rest_offer_is_served_as_the_tired_chips_after_the_end(content: Content):
    """The second mix's offer: rest on energy, answering the tired chip with the chip's own `when` (so the page words
    it as the chip), waiting for the end; day one's hunger rule is the same shape on the hungry chip; day eight's roofs
    card, day nine's wind card and day fifteen's covers card answer their chips as their own `when` and do not wait; the
    ledger's cards answer no chip and never wait for it."""
    chips = {c.chip: c for c in content.chip_infos}
    rest = next(c for c in content.order_cards if c.chip is not None)
    assert (rest.store, rest.chip, rest.after_end, rest.then.model_dump()) == \
        ("energy", "tired", True, {"kind": "tap_card", "card": "rest"})
    assert rest.when == chips["tired"].when
    others = [(c.store, c.chip, c.after_end) for c in content.order_cards if c is not rest]
    assert others[:2] == [("dry_wood", None, False), ("roots", None, False)]   # the opening's; its chapters' follow
    hunger = next(c for c in content.order_cards if c.chip == "hungry")
    assert (hunger.store, hunger.after_end, hunger.when) == ("fullness", True, chips["hungry"].when)
    roofs = next(c for c in content.order_cards if c.chip == "ash_laden")
    assert (roofs.store, roofs.after_end, roofs.when) == ("roof_ash", False, chips["ash_laden"].when)
    draughty = next(c for c in content.order_cards if c.chip == "draughty")
    assert (draughty.store, draughty.after_end, draughty.when) == ("wind_torn", False, chips["draughty"].when)
    frosted = next(c for c in content.order_cards if c.chip == "frosted")
    assert (frosted.store, frosted.after_end, frosted.when) == ("rime", False, chips["frosted"].when)
    assert all(chip is None and not after_end
               for _, chip, after_end in others if chip not in ("hungry", "ash_laden", "draughty", "frosted"))
    assert all(c.when != chips["tired"].when for c in chips.values() if c.chip != "tired")


def test_the_end_feature_is_declared_and_its_lines_are_text(content: Content):
    keys = {t.key for t in content.text_entries}
    assert opening().end_feature in {f.feature for f in content.feature_infos}
    assert content.end_line_keys and set(content.end_line_keys) <= keys


def test_a_new_game_lists_only_the_hands(game_wire: Game):
    v = game_wire.view(new_save(opening_rules()))
    assert [b.lane for b in v.lanes] == ["hands"] and v.runs_out_at is None


@pytest.mark.playthrough
def test_the_finished_opening_serves_the_card_panel_and_the_completed_tab(end_view: View, content: Content):
    v = end_view
    assert opening().end_feature in {u.id for u in v.unlocked} and v.ended_at is not None
    assert [b.lane for b in v.lanes] == ["hands", "rack"]
    done = {c.card for c in v.completed}
    assert {"stand_up", "make_stool", "build_fireback", "gather_wood"} <= done
    assert {"woodcutting", "scavenge"} <= {c.card for c in v.cards} and not done & {c.card for c in v.cards}
    bar = next(s for s in v.skills if s.skill == "scavenging")
    assert bar.level_xp <= bar.xp.start_value and (bar.next_level_xp is None or bar.xp.start_value < bar.next_level_xp)
    assert bar.level_xp == ([0, *opening().curve_items][bar.level - 1]) * 3_600_000
    assert [m.id for m in v.mixes] == [v.active_mix_id] == [opening().text["ui.mix.default"]]
    assert v.greyed_mix_ids == []
