"""The Book (SC51 to SC53): the journal, with the notes that have been on screen, and "Waiting on you", whose rows are the questions."""
from collections.abc import Iterator

from ...story.state import Said
from ..told import BookPart, PageView, PartView
from .desk import Desk
from .said import spoken

TITLES = {BookPart.JOURNAL: "journal", BookPart.WAITING: "heading/waiting"}
"""The page's own word for each part that opens. The others are neutral.py's."""


def book(d: Desk) -> tuple[PartView, ...]:
    parts = {BookPart.JOURNAL: tuple(_pages(d)), BookPart.WAITING: ()}
    return tuple(PartView(part, d.words.page[word], parts[part]) for part, word in TITLES.items() if word in d.words.page)


def _pages(d: Desk) -> Iterator[PageView]:
    """One for each line, by the line's id: Look.read then says which are new. Today's may have come with a scene that is unread. The
    sheets give no page a title, so it has the part's."""
    today, title = d.real.calendar.days, d.words.page.get("journal", "")
    written: list[Said] = sorted((*d.real.story.journal, *(n.said for n in d.real.page.notes)), key=lambda s: s.dawn)
    for said in written:
        if not (d.held and said.dawn >= today):
            yield PageView(said.line, title, said.line not in d.real.page.looked.read, (spoken(d, said, d.facts),), None, None, ())
