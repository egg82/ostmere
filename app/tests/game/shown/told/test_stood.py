"""SC77: what was said last stands in the strip, and a page that is loaded again has it still."""
from dataclasses import replace

from ashfall_app.api.game.view import View
from ashfall_app.design.ids import BeatId
from ashfall_app.game.api import view
from ashfall_app.engine.core.ids import CardId, LineKey
from ashfall_app.game.page import STOOD, Ended, LastVisit, Look, Page, looked, told
from ashfall_app.game.save import decode, encode
from ashfall_app.game.town.telling import read
from ashfall_app.story.state import Finish, Result, Said, Scene
from tests.game.test_scene_of_a_tap import TOLD, fresh


def said(*names: str) -> tuple[Said, ...]:
    return tuple(Said(LineKey(n), f"words {n}", 0) for n in names)


def job(*words: str, at: int = 5) -> Ended:
    return Ended(Result(Finish(CardId("stroll"), 1, None, at), said(*words)), ())


def shown(page: Page, *names: str) -> Page:
    return looked(page, Look(), shown=frozenset(LineKey(n) for n in names))


def stood(page: Page) -> list[str]:
    return [s.line for s in page.stood]


def heard_then_a_new_visit() -> Page:
    page = told(Page(), False, LastVisit(ended=(job("j1"), job("l1", "l2", "l3", at=6)), talk=said("t1")))
    return told(shown(page, "j1", "l1", "l2", "l3", "t1"), True, LastVisit())


def test_what_has_been_on_screen_stands_after_the_next_visit_has_put_it_away() -> None:
    page = heard_then_a_new_visit()
    assert page.last.ended == () and page.last.talk == ()
    assert stood(page) == ["j1", "l3", "t1"], "of a longer one the last line"


def test_a_line_that_was_never_on_screen_or_is_said_to_be_again_adds_nothing() -> None:
    page = told(Page(), False, LastVisit(ended=(job("j1", "j2"),)))
    assert stood(page) == [] and stood(shown(page, "made_up")) == []
    once = shown(page, "j1", "j2")
    assert stood(once) == ["j1", "j2"] and shown(once, "j1", "j2") == once


def test_a_scenes_lines_stand_once_it_has_been_read() -> None:
    scene = Scene(BeatId("one"), said("n1", "n2"))
    assert stood(read(Page(), scene, ())) == ["n1", "n2"]
    assert stood(read(Page(), Scene(BeatId("two"), said("n1", "n2", "n3")), ())) == ["n3"]


def test_the_oldest_go_and_a_line_said_again_moves_to_the_end() -> None:
    page = Page()
    for n in range(STOOD + 3):
        page = read(page, Scene(BeatId("one"), said(f"n{n}")), ())
    assert stood(page) == [f"n{n}" for n in range(3, STOOD + 3)]
    assert stood(read(page, Scene(BeatId("one"), said("n5")), ()))[-2:] == [f"n{STOOD + 2}", "n5"]


def test_the_view_has_them_and_the_save_keeps_them() -> None:
    save = fresh()
    save = decode(encode(replace(save, page=heard_then_a_new_visit())))
    assert [line.text for line in view(save, TOLD).stood] == ["words j1", "words l3", "words t1"]


def test_the_line_over_it_keeps_its_own_description_on_the_wire() -> None:
    assert View.model_fields["top_line"].description and View.model_fields["stood"].description
