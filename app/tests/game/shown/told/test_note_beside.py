"""A note says what it is about (SC53): what its `screen` record has in `beside`."""
from dataclasses import replace

from tests.game.shown.test_view_small import begun, book

from ashfall_app.api.game import words as a
from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.records import Screen
from ashfall_app.engine.core.ids import LineKey
from ashfall_app.game.page import Note
from ashfall_app.game.api import view
from ashfall_app.game.told import Beside, LinkTo
from ashfall_app.story.state import Said


def test_a_note_is_beside_what_its_record_names_and_one_without_is_beside_nothing() -> None:
    made = book()
    record = Screen("screen", "mix", ALWAYS, {"lines": ("about",), "beside": {"part": "mix"}})
    made = replace(made, screens=(*made.screens, record))
    save = begun(made)
    notes = (Note(Said(LineKey("about"), "See.", 0)), Note(Said(LineKey("other"), "Hm.", 0)))
    got = view(replace(save, page=replace(save.page, notes=notes)), made)
    assert [n.beside for n in got.notes] == [Beside(LinkTo.PART, "mix"), None]
    assert wire_view(got).notes[0].beside is not None


def test_a_note_about_a_skill_is_sent_beside_that_skill() -> None:
    made = book()
    record = Screen("screen", "skill_note", ALWAYS, {"lines": ("about",), "beside": {"skill": "crafting"}})
    made = replace(made, screens=(*made.screens, record))
    save = begun(made)
    got = view(replace(save, page=replace(save.page, notes=(Note(Said(LineKey("about"), "See.", 0)),))), made)
    assert wire_view(got).notes[0].beside == a.Beside(to=LinkTo.SKILL, id="crafting")
