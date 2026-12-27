"""Each field the sheets gained on main, seen in a compiled record of the real catalogue."""
import json
from collections import Counter
from dataclasses import fields
from fractions import Fraction
from typing import Any

from tests.design.design_sheets import files

from ashfall_app.design.cards import Card, Standing
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile import owed
from ashfall_app.design.compile.census import census
from ashfall_app.design.compile.source import is_list
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Not, Op
from ashfall_app.design.effect_sheets import compile_effects
from ashfall_app.design.effects import (CardTarget, Cause, Effect, Measured, On, PersonTarget, StateTarget,
                                        StoreTarget)
from ashfall_app.design.parts.kept import Holder
from ashfall_app.design.ids import PLAYER, EffectId, StateId
from ashfall_app.design.parse import parse
from ashfall_app.design.parts.after import After
from ashfall_app.design.records import Answer, Blank, PieceTarget, Screen, StateDef, Stretch
from ashfall_app.engine.core.ids import CardId, StoreId


def rate(made: Catalogue, name: str) -> Effect:
    return made.effects[EffectId(name)]


def test_a_rates_new_fields(made: Catalogue) -> None:
    meals, oil = StoreId("reserve_meals"), StoreId("reserve_oil")
    assert {e.id for e in made.effects.values() if e.on is On.FLOOR} == {"iii-9/r_floor", "iii-9/r_floor_none", "ii-5/r_hair_hold"}
    assert rate(made, "iii-9/r_floor").reaches == (StoreTarget(meals),)
    assert rate(made, "iv-7/r_oil_floor").reaches == (StoreTarget(oil),)
    assert rate(made, "iii-9/r_reserve_draw").out_of == meals
    assert [rate(made, f"iv-7/{i}").out_of for i in ("r_floor_count", "r_floor_overrule")] == [oil, oil]
    assert rate(made, "ii-1/r_walk_stew_raw").amount == Measured("ii-1/r_walk_stew_raw")
    assert rate(made, "iii-7/r_hoard_draw").pool == "iii-7/r_hoard_most"
    assert rate(made, "v-6/r_job_beds_pay").after == After(EffectId("v-6/r_job_beds"), 7)
    assert rate(made, "iii-1/r_sack_hers").every == 2 and rate(made, "iii-1/r_sack_second").every == 4
    assert rate(made, "i-3/r_rack_smoke_on").goes_out_with == "i-2/r_rack_smoke"
    assert rate(made, "ii-4/r_hers_meals").each == (StateTarget(StateId("hers_carts")),)
    assert rate(made, "v-4/r_case_again").each == (Measured("game:short_party"),)


def test_every_claim_word_a_rate_names_is_one_the_sheets_have(made: Catalogue) -> None:
    """Ruling 455."""
    words = {s.id.removeprefix("claim:") for s in made.screens if s.kind == "ui-words" and s.id.startswith("claim:")}
    named = {e.claim_as for e in made.effects.values() if e.claim_as}
    assert named and named <= words, sorted(named - words)


def test_a_rate_is_shown_as_a_card_a_person_or_a_word(made: Catalogue) -> None:
    shown = {e.id: e.shown_as for e in made.effects.values() if e.shown_as}
    assert shown[EffectId("i-1/r_hearth")] == Cause("cause_clay_hearth")
    assert shown[EffectId("i-2/r_rack_smoke")] == CardTarget(CardId("fill_rack"))
    assert Counter(type(s) for s in shown.values()) == {Cause: 171, PersonTarget: 30, CardTarget: 7}


def test_every_holder_is_a_caps(made: Catalogue) -> None:
    """The next rows of the vocabulary's `in` need a home too."""
    assert {e.held_in for e in made.effects.values() if e.held_in} == set(Holder) - {Holder.ROAD_END}  # A word of the vocabulary that no rate holds in.
    assert rate(made, "i-4/r_cellar_roots").held_in is Holder.CELLAR and rate(made, "i-4/r_cellar_roots").amount == Fraction(96)


def test_a_states_a_cards_an_answers_and_a_stretchs_new_fields(made: Catalogue) -> None:
    lists = made.states[StateId("wood_out")].goes_out
    assert [c.value[-1] for c in lists] == ["i-1/r_hearth", "i-1/r_camp_fire"] and {len(c.value) for c in lists} == {4}
    assert {c.id for c in made.cards.values() if c.at_once} == {"near_walk", "far_walk", "door_fight"}
    assert {c.id for c in made.cards.values() if c.at_share} == {
        "lift_long", "lift_short", "lens_lift", "row_lift", "copy_ewer", "copy_heron", "copy_fish", "copy_boy"}
    heirs = {i: [case.value for case in c.standing.share_to] for i, c in made.cards.items() if c.standing and c.standing.share_to}
    assert heirs == {CardId("cook_pot"): ["pot_smoke", "pot_stew", "pot_fat"], CardId("fell_timber"): ["fell_timber_iron"],
                     CardId("dig_ore"): ["dig_ore_iron"], CardId("dress_stone"): ["cut_walls"],
                     CardId("gather_wood"): ["woodcutting"], CardId("n1_gather"): ["n1_cut"], CardId("scavenge"): ["stream_bed"]}
    claimed = {(q.id, a.id, a.claimed_by) for q in made.questions.values() for a in (*q.answers, *q.changes) if a.claimed_by}
    assert claimed == {("o_frost", "stones", "i-5/r_stones"),
                       ("o_mary", "stone", "i-2/r_mary_wall")}
    assert [s.id for s in made.stretches if s.drops_waiting] == ["after-the-ending"]


def test_where_people_things_and_cards_are_drawn(made: Catalogue) -> None:
    of = {kind: [s for s in made.screens if s.kind == kind] for kind in ("people", "scene", "spots", "pages")}
    with_whom = {s.id: s.goes_with[""] for s in of["scene"] if s.goes_with}
    assert with_whom["second_anchor"] == PieceTarget("anchor_stone") and with_whom["the_dog"] == PersonTarget(PLAYER)
    sides = [(s, side, s.fields[side]) for s in of["people"] for side in ("day", "night") if s.fields[side]]
    follows, works = ({(s.id, s.stretch, side) for s, side, there in sides if word in spots(there)} for word in ("follows", "work"))
    assert follows == {(s.id, s.stretch, side) for s in of["people"] for side in s.goes_with} and follows
    assert works == {(s.id, s.stretch, side) for s in of["people"] for side in s.idle} and works
    assert {s.fields["night"] for s in of["scene"] if s.id == "track"} == {None}
    turned = {s.id: s.instead for s in of["spots"] if s.instead}
    assert turned and {case.value for cases in turned.values() for case in cases} <= {s.id for s in of["spots"]}
    lists = {(s.id, name) for s in of["pages"] for name in ("name", "picture") if isinstance(s.fields[name], tuple)}
    assert lists == {("town", "name"), ("watch", "picture"), ("house", "picture")}
    placed = {i: [case.value for case in c.spot] for i, c in made.cards.items() if c.spot}
    assert len(placed) == 224 and placed[CardId("anchor")] == ["forge", "gallery_face", "beds", "post_fire"]


def spots(there: Any) -> list[str]:
    """The spots of one side, but for one that is read from a record further down."""
    spot = there["spot"]
    if "spot" in there.get("before", {}):
        return []
    return [spot] if isinstance(spot, str) else [case.value for case in spot]


def test_a_rate_names_who_has_to_be_on_the_trip(made: Catalogue) -> None:
    assert {e.id: e.person for e in made.effects.values() if e.person} == {EffectId("ii-7/r_strip_meat"): "john"}
    assert {e.id for e in made.effects.values() if e.as_they_leave} == {"ii-7/r_strip_meat", "iv-1/r_clerk_bread"}


def test_a_rate_for_walks_says_whose_place_the_player_takes(made: Catalogue) -> None:
    """Ruling 507."""
    assert {e.id: e.in_place_of for e in made.effects.values() if e.in_place_of} == {"v-3/r_stay_go": "stayer"}


def test_one_season_waits_for_its_bill_and_the_wards_wait_for_a_build(made: Catalogue) -> None:
    """Rulings 432 and 435."""
    assert {b.id: b.bill_from for b in made.beats.values() if b.bill_from} == {"still_turn": Atom(Fact.SEEN, "lift_night")}
    assert {b.id: b.after for b in made.bill if b.after} == dict.fromkeys(("ward_gate", "ward_post", "ward_walk"), ("wall_stakes",))


def test_a_picture_no_page_has_a_name_of_its_own(made: Catalogue) -> None:
    """Ruling 523. A page's picture goes by the page's name."""
    pages: list[Any] = [json.loads(row)["picture"] for path, text in files().items() if path.endswith("pages.jsonl") for row in text.splitlines()]
    paged = {case["picture"] for told in pages if is_list(told) for case in told} | {told for told in pages if isinstance(told, str)}
    named = {s.id: s.fields.get("name") for s in made.screens if s.kind == "pictures"}
    assert paged and named and {name for name, said in named.items() if not said} <= paged
    assert not [name for name, said in named.items() if said and name in paged]


def test_a_picture_says_how_much_of_it_is_shown_and_when_it_has_ash(made: Catalogue) -> None:
    """Ruling 526. The first view that holds, the last always; no ash once the stone is held."""
    pictures = {s.id: s.fields for s in made.screens if s.kind == "pictures"}
    views = pictures["town"]["views"]
    assert isinstance(views, tuple)
    assert (views[0], views[-1]) == (Case(Atom(Fact.STAGE, "kin_beds", Op.AT_LEAST, 1), (960, 832)), Case(ALWAYS, (480, 288)))
    ash = {name: said["ash"] for name, said in pictures.items() if "ash" in said}
    assert len(ash) == 16 and set(ash.values()) == {Not(Atom(Fact.STATE, "stone_held"))}


def test_what_is_owed_is_there(made: Catalogue) -> None:
    kinds = (Card, Standing, Effect, StateDef, Stretch, Answer, Screen, Blank)
    assert owed.FIELDS and all(kind in kinds and name in {f.name for f in fields(kind)} for kind, name in owed.FIELDS)
    assert owed.PASSED.keys() <= {(s.kind, name) for s in made.screens for name in s.fields}
    assert {Measured(name) for name in owed.COUNTED} <= {t for e in made.effects.values() for t in e.each}


SHEET = "iii-9/rates.jsonl"


def compiled_with(**fields: bool) -> Effect:
    rows = [json.loads(line) for line in files()[SHEET].splitlines()]
    bare = [{k: v for k, v in r.items() if k not in ("no_cap", "past_floor")} for r in rows]
    planted = "\n".join(json.dumps(r | fields if r["id"] == "r_reserve_kept" else r) for r in bare)
    assert not list(census({"rates": [(SHEET, r | fields) for r in rows]}))
    made = compile_effects(files() | {SHEET: planted}, parse)
    assert not made.problems, made.problems
    return made.effects[EffectId("iii-9/r_reserve_kept")]


def test_a_rate_may_say_no_cap_and_past_floor() -> None:
    assert (compiled_with(no_cap=True).no_cap, compiled_with(past_floor=True).past_floor) == (True, True)
    bare = compiled_with()
    assert not bare.no_cap and not bare.past_floor
