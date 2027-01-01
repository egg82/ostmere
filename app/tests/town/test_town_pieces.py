"""SC57, SC58 and SC71: what stands in a picture, and what the town is called."""
from dataclasses import replace
from typing import Any

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.evaluate import first
from ashfall_app.design.sides import listed, words
from ashfall_app.game.calendar import Calendar
from ashfall_app.game.drawn import Layer, Light, PieceView
from ashfall_app.game.town import light_at, town_name
from ashfall_app.game.town.pieces import drawn_as, shown
from tests.design.design_sheets import compiled
from tests.town.sheets import Json, facts, file, look, one, person, shows, side, spot, thing, things, town

SPOTS = [spot("yard", 0, (100, 100), None), spot("hill", 3, (200, 50)), spot("gate", 0, (5, 5), None, "post")]


def test_it_shows_from_its_when_until_its_until() -> None:
    made = town(spots=SPOTS, scene=[thing("well", "yard", "seen:dug", until="seen:filled")])
    assert [things(made), things(made, seen__dug=True), things(made, seen__dug=True, seen__filled=True)] == [[], ["well"], []]


def test_a_build_shows_each_of_its_stages() -> None:
    made = town(spots=SPOTS, scene=[thing("pegs", "yard", "stage:barn>=1", until="stage:barn>=2"),
                                    thing("walls", "yard", "stage:barn>=2", until="stage:barn>=3"),
                                    thing("barn", "yard", "stage:barn>=3")])
    assert [things(made, stage__barn=n) for n in range(4)] == [[], ["pegs"], ["walls"], ["barn"]]


def test_one_that_takes_over_hides_the_older_while_it_holds() -> None:
    made = town(spots=SPOTS, scene=[thing("thatch", "yard"),
                                    thing("char", "yard", "seen:fire", stretch="i-2", takes_over=["thatch"])])
    assert (things(made), things(made, seen__fire=True)) == (["thatch"], ["char"])


def test_one_that_is_itself_held_back_goes_on_holding_the_older_back() -> None:
    made = town(spots=SPOTS, scene=[thing("fog", "yard"),
                                    thing("thin", "yard", "seen:wind", takes_over=["fog"]),
                                    thing("thinner", "yard", "seen:sun", stretch="i-2", takes_over=["thin"])])
    assert things(made, seen__sun=True) == ["fog", "thinner"]
    assert things(made, seen__wind=True, seen__sun=True) == ["thinner"]
    assert things(made, seen__wind=True) == ["thin"]


def test_the_real_chains_leave_only_the_newest_drawn() -> None:
    made = compiled()
    drawings = drawn_as([s for s in made.screens if s.kind == "scene"], [s for s in made.screens if s.kind == "scenes"])
    records = {s.id: s for s in drawings}
    newer = {name: [str(older) for older in listed(r.fields.get("takes_over"))] for name, r in records.items()}
    chains = [(a, b, c) for a in newer for b in newer[a] for c in newer[b]]
    assert chains
    for chain in chains:
        held = [replace(records[n], when=ALWAYS, fields={"piece": n} | {k: v for k, v in records[n].fields.items() if k != "until"}) for n in chain]  # some have no art yet
        side = next(s for s in ("day", "night") if records[chain[0]].fields.get(s))
        assert list(shown(facts(made), side, held)) == [chain[0]]


def test_it_stands_at_its_spot_and_a_lower_one_is_drawn_over() -> None:
    made = town(spots=SPOTS, scene=[thing("well", "yard"), thing("cairn", "hill"), thing("lamp", "gate")])
    seen = look(made)
    assert seen is not None and seen.pieces == (PieceView("cairn", None, 200, 50), PieceView("well", None, 100, 100))
    assert (seen.picture, seen.width, seen.height) == ("town", 960, 832)


def test_day_and_night_each_show_where_the_sheet_gives_a_drawing() -> None:
    made = town(spots=SPOTS, scene=[thing("sun", "yard", night=None), thing("glow", "hill", day=None)])
    assert (things(made), things(made, light=Light.NIGHT)) == (["sun"], ["glow"])
    assert things(made, light=Light.COLD) == ["sun"]   # by day: only the colour is its own
    assert things(made, light=Light.DUSK) == things(made, light=Light.DARK) == ["glow"]


def test_the_spot_of_a_thing_may_be_a_list() -> None:
    made = town(spots=SPOTS, scene=[thing("stone", "yard")])
    either = [{"when": "seen:carried", "spot": "hill"}, {"when": "always", "spot": "yard"}]
    moved = town(spots=SPOTS, scene=[thing("stone", either)])
    seen = look(moved, seen__carried=True)
    assert things(made) == ["stone"] and seen is not None and seen.pieces == (PieceView("stone", None, 200, 50),)


def states(made: Catalogue, light: Light = Light.DAY, **state: Any) -> dict[str, str | None]:
    seen = look(made, light=light, **state)
    assert seen is not None
    return {p.piece: p.state for p in seen.pieces}


def test_a_thing_is_drawn_in_the_state_of_the_day_or_the_night_and_the_first_case_that_holds() -> None:
    lit = [{"when": "seen:fed", "state": "burning"}, {"when": "always", "state": "cold"}]
    made = town(spots=SPOTS, scene=[thing("lamp", "yard")], scenes=[shows("i-1/lamp", "out", lit)])
    assert states(made) == states(made, seen__fed=True) == {"lamp": "out"}
    assert (states(made, Light.NIGHT), states(made, Light.NIGHT, seen__fed=True)) == ({"lamp": "cold"}, {"lamp": "burning"})


def test_a_thing_with_no_row_has_no_state_and_one_whose_row_shows_nothing_is_not_there() -> None:
    fed = [{"when": "seen:fed", "state": None}, {"when": "always", "state": "whole"}]
    made = town(spots=SPOTS, scene=[thing("well", "yard"), thing("loaf", "hill")], scenes=[shows("i-1/loaf", fed)])
    assert (states(made), states(made, seen__fed=True)) == ({"well": None, "loaf": "whole"}, {"well": None})


def test_two_stretches_records_of_one_name_each_have_their_own_state() -> None:
    made = town(spots=SPOTS, scene=[thing("oven", "yard", piece="old"), thing("oven", "hill", piece="new", stretch="i-2")],
                scenes=[shows("i-1/oven", "bare"), shows("i-2/oven", "roofed")])
    assert states(made) == {"old": "bare", "new": "roofed"}


def test_a_row_for_a_record_that_is_not_there_is_a_fault() -> None:
    with pytest.raises(AssertionError, match="names 0 records"):
        town(scene=[thing("well", "yard")], scenes=[shows("i-1/wall", "whole")])


def test_nothing_of_a_stretch_shows_before_it_opens() -> None:
    made = town(spots=SPOTS, scene=[thing("well", "yard", stretch="i-2")])
    assert things(made) == ["well"] and things(made, **{"opened__i-2": False}) == []


def test_a_page_takes_the_first_picture_that_holds_and_its_name() -> None:
    pages = [{"place": "town", "name": [{"when": "seen:named", "name": "Hopeful"}, {"when": "always", "name": "Camp"}],
              "opens": "always", "picture": [{"when": "seen:moved", "picture": "upper"}, {"when": "always", "picture": "town"}]}]
    made = town(pages=pages, pictures=[one("town"), one("upper", "480 x 288")])
    before, after = look(made), look(made, seen__moved=True)
    assert before is not None and after is not None
    assert (before.picture, after.picture, after.width, after.height) == ("town", "upper", 480, 288)
    assert (town_name(made, facts(made)), town_name(made, facts(made, seen__named=True))) == ("Camp", "Hopeful")
    assert before.shows == "Camp"


def test_a_record_that_names_no_piece_shows_the_one_its_row_names() -> None:
    bare = {k: v for k, v in thing("well", "yard")[1].items() if k != "piece"}
    row = shows("i-1/well", "up") | {"piece": "stone_well"}
    seen = look(town(spots=SPOTS, scene=[("i-1", bare)], scenes=[row]))
    assert seen is not None and [p.piece for p in seen.pieces] == ["stone_well"]


def test_a_row_with_a_foot_draws_its_piece_there_and_what_is_beside_it_keeps_to_the_spot() -> None:
    scene = [thing("well", "yard"), thing("pail", "yard")]
    rows = [shows("i-1/well", "up") | {"foot": [7, 9]}, shows("i-1/pail", "up") | {"foot": None}]
    seen = look(town(spots=SPOTS, scene=scene, scenes=rows))
    plain = look(town(spots=SPOTS, scene=scene, scenes=[shows("i-1/well", "up"), shows("i-1/pail", "up")]))
    assert seen is not None and plain is not None
    before = {p.piece: (p.x, p.y) for p in plain.pieces}
    assert (7, 9) not in before.values()
    assert {p.piece: (p.x, p.y) for p in seen.pieces} == before | {"well": (7, 9)}


def test_a_thing_stands_at_the_bottom_middle_of_its_spots_ground_and_a_person_on_the_spot() -> None:
    """Ruling 539: only where the spot says its ground and the row has no foot. What is beside it keeps to the spot."""
    spots = [spot("follows", 0, row=None) | {"picture": None, "at": None}, spot("yard", 2, (100, 50)) | {"box": [100, 50, 181, 90]}, spot("door", 1, (30, 40))]
    scene = [thing("well", "yard"), thing("sack", "yard"), thing("post", "door"), ("i-1", thing("pail", "follows")[1] | {"with": {"piece": "well"}})]
    rows = [shows("i-1/sack", "seen", "seen") | {"foot": [7, 9]}]
    book = town([person("ann", side("yard"), side("yard"))], spots, scene, scenes=rows)
    for light in (Light.DAY, Light.NIGHT):
        seen = look(book, light=light)
        assert seen is not None
        assert {p.piece: (p.x, p.y) for p in seen.pieces} == {"well": (140, 90), "sack": (7, 9), "post": (30, 40), "pail": (114, 50)}
        assert [(f.x, f.y) for f in seen.figures] == [(100, 50)]


def test_what_lies_flat_is_under_all_that_stands_however_low_its_foot() -> None:
    scene = [thing("cairn", "hill"), thing("frost", "yard"), thing("glow", "yard"), thing("beam", "hill")]
    rows = [shows("i-1/cairn", "up"), shows("i-1/frost", "white") | {"layer": "ground"},
            shows("i-1/glow", "red") | {"layer": "ground_light"}, shows("i-1/beam", "warm") | {"layer": "light"}]
    seen = look(town(spots=SPOTS, scene=scene, scenes=rows))
    assert seen is not None
    assert [(p.piece, p.layer) for p in seen.pieces] == [
        ("frost", Layer.GROUND), ("glow", Layer.GROUND_LIGHT), ("cairn", Layer.STANDING), ("beam", Layer.LIGHT)]


@pytest.mark.parametrize("light", [Light.DAY, Light.NIGHT])
def test_what_burns_is_drawn_over_all_that_stands_and_under_the_light_only_while_it_burns(light: Light) -> None:
    state: list[Json] = [{"when": "x", "state": "lit"}, {"when": "always", "state": "laid"}]
    rows = [shows("i-1/fire", state, state) | {"foot": [7, 9]}, shows("i-1/cairn", "up", "up"), shows("i-1/beam", "warm", "warm") | {"layer": "light"}]
    made = town(spots=SPOTS, scene=[thing("beam", "hill"), thing("fire", "yard"), thing("cairn", "hill")], scenes=rows, states=["x"],
                files=[file("fire", "lit", "lit", flames="flames")])
    cold, lit = look(made, light=light), look(made, light=light, state__x=True)
    assert cold is not None and lit is not None
    assert [p.state for p in cold.pieces] == ["laid", "up", "warm"]
    assert [(p.piece, p.state, p.layer) for p in lit.pieces] == [("fire", "lit", Layer.STANDING), ("cairn", "up", Layer.STANDING),
                                                                 ("fire", "flames", Layer.FLAME), ("beam", "warm", Layer.LIGHT)]
    assert {(p.x, p.y) for p in lit.pieces if p.piece == "fire"} == {(7, 9)}


def test_a_picture_with_no_size_in_pixels_is_not_drawn() -> None:
    assert look(town(pictures=[one("town", "as the Map tab")])) is None


def test_it_is_day_from_a_dawn_to_nightfall_and_night_to_the_next() -> None:
    calendar = Calendar(first_dawn=50_000, dawns=2)
    dawn = 50_000 + 86_400
    assert [light_at(calendar, t) for t in (dawn, dawn + 43_199, dawn + 43_200, dawn + 86_399)] == [
        Light.DAY, Light.DAY, Light.NIGHT, Light.NIGHT]


@pytest.mark.parametrize("spot_name", ["ridge_wall", "stream_wall", "houses"])
def test_what_shares_a_long_ground_has_a_foot_of_its_own(spot_name: str) -> None:
    """Ruling 539: the bottom middle of such a ground is far from where these stand, and the houses would be one on another."""
    screens = compiled().screens
    feet = {r.id: r.fields.get("foot") for r in screens if r.kind == "scenes"}
    there = [feet[r.id] for r in screens if r.kind == "scene" and (first(words(r.fields["spot"]), lambda _: True) == spot_name) and r.id in feet]
    assert there and None not in there
    assert spot_name != "houses" or len(set(there)) == len(there)


def test_a_record_that_names_a_list_of_pieces_shows_each_of_them_the_first_on_top():
    """Ruling 548b: a flat stone over a faint patch, both under everybody. The row names a state for each."""
    stone = thing("stone", "yard")
    record = (stone[0], stone[1] | {"piece": ["flat_stone", "ground_ring"]})
    row = shows("i-1/stone", ["set", "patch"]) | {"layer": "ground"}
    seen = look(town(scene=[record], spots=SPOTS, scenes=[row]))
    assert seen is not None
    assert [(p.piece, p.state, p.layer) for p in seen.pieces] == [("ground_ring", "patch", Layer.GROUND), ("flat_stone", "set", Layer.GROUND)]


@pytest.mark.parametrize("chain", [("i-0",), ("i-0", "i-1")])
def test_the_flat_stone_is_there_from_the_cleared_spot_on_in_both_the_first_stretches(chain: tuple[str, ...], monkeypatch: pytest.MonkeyPatch):
    """Ruling 548b."""
    monkeypatch.setattr("tests.town.sheets.STRETCHES", chain)

    def stones(**state: Any) -> int:
        seen = look(compiled(), state__player_is="town", **state)
        assert seen is not None
        return [p.piece for p in seen.pieces].count("flat_stone")
    assert stones(stage__stand_up=3, done__stand_up=True, done__clear_spot=True, stage__clear_spot=2,
                  state__cart_news=len(chain) > 1) == 1   # which ends the opening
    if chain == ("i-0",):
        assert stones(stage__stand_up=3, done__stand_up=True) == 0
