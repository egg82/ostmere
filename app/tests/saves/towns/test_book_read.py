"""A page of the Book that the player has read stays read (SC51), and only a page that is there is kept."""
from dataclasses import replace

from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.records import Screen, Slot
from tests.saves.towns.conftest import GAME, SHOWN, Town
from tests.saves.towns.test_coming_home import NOTHING
from tests.story.small import line

PAGE = line("written", Slot.JOURNAL)
WORDS = tuple(Screen("ui-words", f"{kind}:{name}", ALWAYS, {"kind": kind, "text": text})
              for kind, name, text in (("person", "journal", "the journal"), ("heading", "day_page", "Leaf {n}")))


def new_pages(town: Town) -> list[str]:
    return town.open()["view"]["book"]["new_page_ids"]


def read(town: Town, *pages: str) -> None:
    assert town.post("/look", {**NOTHING, "page_ids": list(pages)}).status_code == 204


def written(town: Town) -> str:
    """A town whose journal has one page, and that page's id."""
    town.serve(catalogue=replace(GAME, lines={**GAME.lines, Slot.JOURNAL: (PAGE,)}, line_ids=GAME.line_ids | {PAGE.id}, screens=(*GAME.screens, *WORDS)))
    town.begin()
    town.open()
    town.act(SHOWN, 0)
    (page,) = new_pages(town)
    return page


def test_a_page_that_was_read_is_not_new_after_a_reload(town: Town):
    read(town, written(town))
    assert new_pages(town) == []


def test_a_page_the_book_does_not_have_is_not_kept(town: Town):
    page = written(town)
    read(town, "day_99_1", str(PAGE.id))
    assert new_pages(town) == [page]
    assert not town.save().page.looked.read
