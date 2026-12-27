"""The map's sheets in a view (SC34): what is on each now, new until it is looked at."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case, Condition, Fact, Name, Value
from ashfall_app.design.ids import PlaceId
from ashfall_app.design.parts.maps import Ground, MapMark, MapName, MapSheet
from ashfall_app.design.records import Screen
from ashfall_app.game.drawn import MarkView, NameView, SheetView
from ashfall_app.game.known import Seam
from ashfall_app.game.show.desk import desk
from ashfall_app.game.show.map.sheets import sheets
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
