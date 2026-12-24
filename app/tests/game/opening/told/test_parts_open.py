"""Parts of the page open one by one in the opening, and all of them are there from the stretch after it on."""
from dataclasses import replace

from ashfall_app.api.game.convert import wire_view
from ashfall_app.api.game.view import View as Wired
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.ids import OPENING
from ashfall_app.design.opening.opens import Opens, PagePart
from ashfall_app.design.records import Screen
from ashfall_app.engine.core.ids import SkillId, StoreId
from ashfall_app.game.api import new_save, view
from ashfall_app.game.save import Save
from ashfall_app.game.screen import View
from ashfall_app.game.told import OpenView
from ashfall_app.game.work import ScreenKind
from tests.api.reset.view_made import made_view
from tests.game.joined import book, start
from tests.game.opening.player import catalogue
from tests.story.small import flag


def test_the_rules_tab_opens_with_its_record_and_is_there_after_the_opening() -> None:
    made = replace(small(), opens=Opens({PagePart.RULES: flag("evening")}))
    shut, open_, after = (view(save, made) for save in (there(made, True), there(made, True, evening=True), there(made, False)))
    assert [ScreenKind.RULES in {s.screen for s in seen.screens} for seen in (shut, open_, after)] == [False, True, True]


def small() -> Catalogue:
    opens = Opens({PagePart.MIX: flag("pegs"), PagePart.BOOK: flag("pen")}, {StoreId("ore"): flag("pegs")}, {SkillId("digging"): flag("pen")})
    return replace(book(), opens=opens, screens=(Screen("pages", "town", ALWAYS, {"name": "the town"}),))


def there(made: Catalogue, first_day: bool, **states: bool) -> Save:
    save = start(made, ore=60)
    opened = frozenset({OPENING}) if first_day else save.story.opened
    return replace(save, story=replace(save.story, opened=opened, states={**save.story.states, **states}))


def test_a_part_a_store_and_a_skill_open_by_their_own_records() -> None:
    made = small()
    bare, pegs, pen = (view(there(made, True, **on), made) for on in ({}, {"pegs": True}, {"pen": True}))
    assert (bare.opened, bare.stores) == (OpenView((), ()), ()), "ore is held, and hasn't opened"
    assert pegs.opened == OpenView((PagePart.MIX,), ()) and [s.store for s in pegs.stores] == ["ore"], "the wood is held and has no record"
    assert pen.opened == OpenView((PagePart.BOOK,), (SkillId("digging"),)) and pen.stores == ()


def test_after_the_opening_every_part_is_open_and_a_store_shows_once_it_was_held() -> None:
    made = small()
    seen = view(there(made, False), made)
    assert seen.opened is None and {s.store for s in seen.stores} == {"ore", "dry_wood"}


def sent(seen: View) -> Wired:
    return wire_view(replace(made_view(), opened=seen.opened))


def test_the_wire_has_what_is_open_and_null_after() -> None:
    made = small()
    save = there(made, True, pegs=True, pen=True)
    assert sent(view(save, made)).model_dump(mode="json")["opened"] == {"open_parts": ["mix", "book"], "open_skills": ["digging"]}
    assert sent(view(there(made, False), made)).opened is None


def test_nothing_of_the_real_opening_is_open_as_it_begins() -> None:
    made = catalogue()[0]
    seen = view(new_save(made, 7, 0), made)
    assert set(made.opens.parts) == set(PagePart) and (len(made.opens.stores), len(made.opens.skills)) == (12, 4)
    assert seen.opened == OpenView((), ()) and seen.stores == ()
