"""The Book over the wire: the view says which pages are new, and the words are a reply of their own, whose revision moves only when
they do."""
from dataclasses import replace

from ashfall_app.api.game.convert import wire_book, wire_view
from ashfall_app.design.ids import PersonId
from ashfall_app.engine.core.ids import LineKey
from ashfall_app.game.views.book import BookPart, PageView, PartView
from ashfall_app.game.told import Spoken, Voice
from tests.api.reset.view_made import made_view

SAID = Spoken(line=LineKey("x1"), text="Painted it.", voice=Voice.JOURNAL, person=None, name=None, face=None, struck=False, tap=None, links=())


def page(i: str, new: bool, *lines: Spoken) -> PageView:
    return PageView(page=i, title=f"Page {i}", new=new, lines=lines or (SAID,), person=None, sketch=None, gone=())


def told(*pages: PageView):
    return replace(made_view(), book=(PartView(BookPart.JOURNAL, "Journal", pages),
                                      PartView(BookPart.PEOPLE, "People", (replace(page("f1", True), person=PersonId("p00")),))))


def test_the_view_names_the_new_pages_in_the_books_order_and_holds_none_of_their_words():
    sent = wire_view(told(page("j1", False), page("j2", True)))
    assert sent.book.new_page_ids == ["j2", "f1"]
    assert sent.book.person_ids == ["p00"]
    assert "Painted it." not in sent.model_dump_json()


def test_the_words_carry_the_views_revision_which_a_read_page_does_not_move():
    new, read = told(page("j1", True)), told(page("j1", False))
    assert wire_book(new).revision == wire_view(new).book.revision == wire_view(read).book.revision
    assert [p.page for c in wire_book(read).chapters for p in c.pages] == ["j1", "f1"]


def test_a_changed_page_moves_the_revision():
    was = wire_view(told(page("j1", False))).book.revision
    assert wire_view(told(page("j1", False, replace(SAID, text="Painted it twice.")))).book.revision != was
