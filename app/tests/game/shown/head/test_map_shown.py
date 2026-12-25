"""The map's sheets in a view (SC34): what is on each now, new until it is looked at."""
from dataclasses import replace

import pytest

from ashfall_app.api.game import requests as r
from ashfall_app.api.game.asked import seen
from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Condition, Fact, Name, Op, Value
from ashfall_app.design.ids import PlaceId
from ashfall_app.design.parts.maps import Ground, Lamps, MapMark, MapName, MapSheet, RimEnd, RimPart, Shape
from ashfall_app.design.records import Screen
from ashfall_app.game.drawn import LampState, LampView, Layer, MarkView, NameView, PieceView, SheetView
from ashfall_app.game.known import Seam
from ashfall_app.game.show.desk import desk
from ashfall_app.game.show.map import sheets as map_sheets
from ashfall_app.game.show.map.sheets import sheets
from ashfall_app.game.show.places import screens
from ashfall_app.game.work import ScreenKind
from tests.economy.towns import facts_of
from tests.game.late_save import Ids, late_save
from tests.game.shown.test_view_small import begun, book, word
from tests.story import small
from tests.story.conftest import made

__all__ = ["made"]

NO = small.flag("never")
TOWN = PlaceId("town")


def sheet(name: str = "near", when: Condition = ALWAYS, ground: tuple[Ground, ...] = ()) -> MapSheet:
    return MapSheet(name, "heading:map_near", when, (Case(NO, "a hill"), Case(ALWAYS, "a road")),
                    (MapMark(TOWN, ALWAYS, (Case(NO, (1, 1)), Case(ALWAYS, (2, 3)))), MapMark(TOWN, NO, (Case(ALWAYS, (4, 4)),)),
                     MapMark(PlaceId("mill"), ALWAYS, (Case(ALWAYS, (5, 5)),))),
                    (MapName("heading:map_hill", ALWAYS, (Case(ALWAYS, (6, 7)),)), MapName("heading:map_hill", NO, (Case(ALWAYS, (8, 8)),))), ground)


def drawn(*maps: MapSheet, files: tuple[Screen, ...] = ()) -> Catalogue:
    made = book()
    shut = Screen("pages", "mill", NO, {"name": "the mill"})
    return replace(made, screens=(*made.screens, word("heading", "map_near"), word("heading", "map_hill"), shut, *files), maps=maps)


def shown(made: Catalogue) -> tuple[SheetView, ...]:
    return sheets(desk(begun(made), made, Seam()))


def test_only_what_holds_is_on_a_sheet_that_has_opened() -> None:
    """A mark waits for its page too."""
    near, = shown(drawn(sheet(), sheet("far", NO)))
    assert (near.sheet, near.title, near.new) == ("near", "the map_near", True)
    assert near.marks == (MarkView(TOWN, 2, 3),) and near.names == (NameView("the map_hill", 6, 7),)
    assert (near.picture.picture, near.picture.shows, near.picture.width, near.picture.height) == ("map_near", "a road", 960, 832)


def test_the_ground_is_sent_in_order_each_thing_where_it_lies() -> None:
    line = Ground("road", ALWAYS, Shape.LINE, (Case(NO, ((0, 0), (1, 1))), Case(ALWAYS, ((10, 40), (30, 90), (20, 60)))))
    ground = (line, Ground("gone", NO, Shape.AT, (Case(ALWAYS, ((1, 1),)),)), Ground("hill", ALWAYS, Shape.BOX, (Case(ALWAYS, ((0, 0), (20, 10))),)),
              Ground("post", ALWAYS, Shape.AT, (Case(NO, ((1, 1),)), Case(ALWAYS, ((7, 8),)))))
    row = Screen("files", "map_near_road", ALWAYS, {"state": "2", "file": "bent", "frames": None, "ms": None})
    near, = shown(drawn(sheet(ground=ground), files=(row,)))
    assert near.picture.pieces == (
        PieceView("map_near_road", "bent", 20, 90, layer=Layer.GROUND), PieceView("map_near_hill", None, 10, 10, layer=Layer.GROUND),
        PieceView("map_near_post", None, 7, 8, layer=Layer.LAID))


def test_a_sheet_is_new_until_the_page_says_it_was_looked_at() -> None:
    made = drawn(sheet(), sheet("far"))
    look = seen(r.LookRequest(card_ids=[], question_ids=[], page_ids=[], note_ids=[], other_ids=["near", "nowhere"]), made).look
    assert look.sheets == {"near"}
    save = begun(made)
    at = desk(replace(save, page=replace(save.page, looked=look)), made, Seam())
    assert [(s.sheet, s.new) for s in sheets(at)] == [("near", False), ("far", True)]


def test_a_sheet_goes_out_on_the_wire_with_its_names() -> None:
    from ashfall_app.game.api import view
    made = drawn(sheet())
    got, = wire_view(view(begun(made), made)).map
    assert [(m.place, m.name, m.x, m.y) for m in got.marks] == [("town", "the town", 2, 3)]
    assert [(n.text, n.x, n.y) for n in got.names] == [("the map_hill", 6, 7)]


def test_each_cairn_has_an_unlit_lamp_from_when_the_sheet_says() -> None:
    road = ((5, 9), (5, 8), (5, 7))
    near, far = shown(drawn(replace(sheet(), lamps=Lamps(ALWAYS, road)), replace(sheet("far"), lamps=Lamps(NO, road))))
    assert near.lamps == tuple(LampView(x, y, LampState.UNLIT) for x, y in road) and far.lamps == ()


RIM = (RimPart("home", ALWAYS, Shape.AT, (Case(ALWAYS, ((5, 10),)),), None),
       RimPart("gone", NO, Shape.AT, (Case(ALWAYS, ((1, 1),)),), None),
       RimPart("road", ALWAYS, Shape.LINE, (Case(NO, ((0, 0), (1, 1))), Case(ALWAYS, ((5, 10), (5, 9), (5, 8), (5, 7)))), RimEnd.LAMP_REACHED))


@pytest.mark.parametrize(("reached", "road"), [(0, ((5, 10),)), (2, ((5, 10), (5, 9), (5, 8))), (3, ((5, 10), (5, 9), (5, 8), (5, 7)))])
def test_the_rim_is_what_holds_and_stops_where_the_light_does(monkeypatch: pytest.MonkeyPatch, reached: int,
                                                             road: tuple[tuple[int, int], ...]) -> None:
    def light(_: object) -> int:
        return reached
    monkeypatch.setattr(map_sheets, "_reached", light)
    near, far = shown(drawn(replace(sheet(), lamps=Lamps(ALWAYS, ((5, 9), (5, 8), (5, 7))), rim=RIM, rim_from=ALWAYS),
                            replace(sheet("far"), rim=RIM, rim_from=NO)))
    assert near.rim == (((5, 10),), road) and far.rim == ()


@pytest.mark.parametrize(("rim_from", "when", "dunes"), [(ALWAYS, ALWAYS, True), (ALWAYS, NO, False), (ALWAYS, None, False), (NO, ALWAYS, False)])
def test_dunes_run_round_a_drawn_rim_while_the_sheet_says(rim_from: Condition, when: Condition | None, dunes: bool) -> None:
    near, = shown(drawn(replace(sheet(), rim=RIM[:1], rim_from=rim_from, rim_dunes=when)))
    assert near.dunes is dunes


def test_the_lamps_and_the_rim_go_out_on_the_wire() -> None:
    from ashfall_app.game.api import view
    made = drawn(replace(sheet(), lamps=Lamps(ALWAYS, ((5, 9), (5, 8))), rim=RIM[:1], rim_from=ALWAYS, rim_dunes=ALWAYS))
    got, = wire_view(view(begun(made), made)).map
    assert [(x.x, x.y, x.lamp) for x in got.lamps] == [(5, 9, LampState.UNLIT), (5, 8, LampState.UNLIT)]
    assert [[(x.x, x.y) for x in line.points] for line in got.rim] == [[(5, 10)]] and got.dunes


@pytest.mark.parametrize("found", [False, True])
def test_a_name_on_the_whole_land_waits_for_its_drawing(made: Catalogue, found: bool) -> None:
    d = desk(late_save(Ids.of(made)), made, Seam())
    ends = {(Fact.DONE, f"found_{x}"): found for x in ("gate", "stop", "halt", "wool")}
    d.work.facts = facts_of(made, {(Fact.SEEN, "near_bank"): True, (Fact.STATE, "o_go_on"): True} | ends)
    land = next(s for s in sheets(d) if s.sheet == "whole_land")
    drawn = {p.piece.removeprefix("map_whole_land_") for p in land.picture.pieces}
    named = {n.text for n in land.names}
    theirs = {made.called[f"heading:map_{x}"] for x in ("gate", "stop", "halt", "wool")}
    assert named & theirs == (theirs if found else set())
    assert drawn & {"gate_house", "stop", "halt", "wool"} == ({"gate_house", "stop", "halt", "wool"} if found else set())


WALL: dict[Name, Value] = {(Fact.SEEN, "map_sheet"): True, (Fact.SEEN, "B24"): True, (Fact.OPENED, "i-7"): True}


@pytest.mark.parametrize("read", [1, 3, 5])
def test_a_part_of_the_wall_that_isnt_read_is_blank(made: Catalogue, read: int) -> None:
    d = desk(late_save(Ids.of(made)), made, Seam())
    d.work.facts = facts_of(made, WALL | {(Fact.STATE, "wall_sheets"): read})
    road, wall = sheets(d)
    assert (road.sheet, wall.sheet) == ("ashwood_road", "waystation_map")
    parts = {p.piece.removeprefix("map_waystation_map_").partition("_")[0] for p in wall.picture.pieces}
    assert parts == {"edges", "one", "two", "three", "four", "five"} - {*("two", "three", "four", "five")[read - 1:]}


@pytest.mark.parametrize("there", [True, False])
def test_the_tab_comes_with_the_first_sheet(made: Catalogue, there: bool) -> None:
    d = desk(late_save(Ids.of(made)), made, Seam())
    d.work.facts = facts_of(made, {(Fact.OPENED, "i-7"): True, (Fact.SEEN, "map_sheet"): there})
    assert bool(sheets(d)) is there and (ScreenKind.MAP in {s.screen for s in screens(d)}) is there


def test_a_place_that_moved_is_marked_where_it_is_now(made: Catalogue) -> None:
    d = desk(late_save(Ids.of(made)), made, Seam())
    d.work.facts = facts_of(made, WALL | {(Fact.STATE, "site"): "patch"})
    assert Atom(Fact.STATE, "site", Op.IS, "patch") in {c.when for m in made.maps[0].marks for c in m.at}
    assert [(m.place, m.x, m.y) for m in sheets(d)[0].marks] == [("town", 470, 700), ("post", 670, 215)]
