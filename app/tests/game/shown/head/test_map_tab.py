"""The map's tab is there once the sheets' `map_opens` holds, and is marked until it is opened (SC3, SC34)."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Condition, Fact
from ashfall_app.design.records import Screen
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.show.desk import desk
from ashfall_app.game.show.places import screens
from ashfall_app.game.work import ScreenKind
from tests.economy.towns import facts_of
from tests.game.late_save import Ids, late_save
from tests.game.shown.test_view_small import begun, book
from tests.story import small
from tests.story.conftest import made

__all__ = ["made"]


def tabs(save: Save, made: Catalogue) -> dict[ScreenKind, bool]:
    return {s.screen: s.new for s in screens(desk(save, made, Seam()))}


def mapped(when: Condition) -> Catalogue:
    made = book()
    return replace(made, screens=(*made.screens, Screen("screen", "map_opens", when, {})))


@pytest.mark.parametrize(("when", "there"), [(ALWAYS, True), (small.flag("never"), False)])
def test_the_maps_tab_waits_for_its_record(when: Condition, there: bool) -> None:
    made = mapped(when)
    got = tabs(begun(made), made)
    assert (ScreenKind.MAP in got) is there


def test_it_is_marked_until_it_has_been_opened() -> None:
    made = mapped(ALWAYS)
    save = begun(made)
    assert tabs(save, made)[ScreenKind.MAP] is True
    looked = replace(save.page.looked, screens=save.page.looked.screens | {"map"})
    assert tabs(replace(save, page=replace(save.page, looked=looked)), made)[ScreenKind.MAP] is False


@pytest.mark.parametrize(("seen", "there"), [(True, True), (False, False)])
def test_the_sheets_open_it_with_the_map_sheet(made: Catalogue, seen: bool, there: bool) -> None:
    d = desk(late_save(Ids.of(made)), made, Seam())
    d.work.facts = facts_of(made, {(Fact.OPENED, "i-7"): True, (Fact.SEEN, "map_sheet"): seen})
    assert (ScreenKind.MAP in {s.screen for s in screens(d)}) is there
