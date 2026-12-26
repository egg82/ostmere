"""A sound placed on a scene's lines (SC62) and a word of a line that is a link (SC79): carried, and a fault where one is wrong."""
from collections.abc import Mapping
from dataclasses import replace
from typing import Any

import pytest
from tests.design.design_sheets import compiled
from tests.economy.saying.asking import said

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile import checks
from ashfall_app.design.compile.placed import placed
from ashfall_app.game.api import new_save
from ashfall_app.game.save import Save

pytestmark = pytest.mark.usefixtures("made")


def row(name: str) -> Mapping[str, object]:
    return next(s for s in compiled().screens if s.id.rpartition("/")[2] == name).fields


def changed(name: str, fields: Mapping[str, Any]) -> Catalogue:
    made = compiled()
    return replace(made, screens=tuple(
        replace(s, fields={k: v for k, v in {**s.fields, **fields}.items() if v is not None}) if s.id.rpartition("/")[2] == name else s
        for s in made.screens))


def test_they_are_carried_and_the_real_sheets_pass() -> None:
    assert (row("music_sun")["on_line"], row("music_sun")["far_line"]) == ("B13.2", "B13.1")
    assert row("music_ridge")["on_line"] == ("ridge.2", "ridge.2.2")
    assert row("state:credits_art")["link_words"] and str(row("state:credits_art")["link"]).startswith("https://")
    assert list(placed(compiled())) == list(checks.linked(compiled())) == []


@pytest.mark.parametrize(("fields", "fault"), [
    ({"on_line": "B13.9"}, "no line B13.9"),
    ({"on_line": ("B13.2", "ridge.2")}, "in more than one scene"),
    ({"on_line": ("B13.2", "B13.1")}, "far_line B13.1 is no earlier line of the scene"),
    ({"far_line": "ridge.2"}, "far_line ridge.2 is no earlier line of the scene"),
    ({"far_line": "B13.2"}, "far_line B13.2 is no earlier line of the scene"),
    ({"off_line": {"line": "B13.1", "how": "cut"}}, "off_line B13.1 is no later line of the scene"),
    ({"off_line": {"line": "B13.9", "how": "fade"}}, "no line B13.9"),
    ({"off_line": {"line": "B13.2", "how": "stop"}}, "off_line is a line and how"),
    ({"on_line": None}, "go with an on_line"),
    ({"plays": "silence"}, "only a once, a bed or music is placed"),
])
def test_a_placed_sound_with_a_fault_is_said(fields: dict[str, Any], fault: str) -> None:
    found = [said for said in placed(changed("music_sun", fields)) if said.startswith("i-5/music_sun:")]
    assert len(found) == 1 and fault in found[0], found


def test_it_may_start_on_one_of_several_lines_of_its_scene() -> None:
    assert list(placed(changed("music_sun", {"on_line": ("B13.2", "B13.1"), "far_line": None}))) == []


def test_a_placed_piece_is_played_by_no_record_that_isnt_placed() -> None:
    found = list(placed(changed("music_ridge", {"asset": row("music_sun")["asset"], "on_line": None})))
    assert found == ["open_tune: placed by one record, and played unplaced by another"]


@pytest.mark.parametrize("fields", [{"link_words": "nobody"}, {"link": None}, {"link_words": None}])
def test_a_link_goes_with_words_of_its_line(fields: dict[str, Any]) -> None:
    assert len(list(checks.linked(changed("state:credits_art", fields)))) == 1


@pytest.fixture(scope="module")
def save(made: Catalogue) -> Save:
    return new_save(made, 7, 20 * 3600)


@pytest.mark.parametrize(("line", "words"), [
    ("table_forms.11", "Twenty-eight meals a day"), ("card_hoard_told", "Twenty-eight meals a day"),
    ("card_far_table_grown", "them 30 meals a day"),
    ("far_settled.4.v3", "Thirty meals a day"), ("chatter.3660.v3", "Thirty meals"), ("yard_panes_text", "take 1/3 less fat")])
def test_a_rate_is_said_as_itself(made: Catalogue, save: Save, line: str, words: str) -> None:
    assert words in said(save, made, line)
