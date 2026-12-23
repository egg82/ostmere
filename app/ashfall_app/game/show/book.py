"""The Book (SC51 to SC53): the journal, with the notes that have been on screen, and "Waiting on you", whose rows are the questions."""
from collections.abc import Iterator

from ..told import BookPart, PageView, PartView
from .before import kept_back
from .desk import Desk
from .said import all_spoken

TITLES = {BookPart.JOURNAL: "journal", BookPart.WAITING: "heading/waiting"}
"""The page's own word for each part that opens. The others are neutral.py's."""


def book(d: Desk) -> tuple[PartView, ...]:
    parts = {BookPart.JOURNAL: tuple(_pages(d)), BookPart.WAITING: ()}
    return tuple(PartView(part, d.words.page[word], parts[part]) for part, word in TITLES.items() if word in d.words.page)


def _pages(d: Desk) -> Iterator[PageView]:
    """One for each day that something was written or noted, in the words of that day (EN80): what was written first, then the notes.
    Its id counts its lines, so a page that gets one more is new again."""
    journal, notes = d.real.story.journal, tuple(n.said for n in d.real.page.notes)
    for dawn in sorted({said.dawn for said in (*journal, *notes)}):
        lines = all_spoken(d, (s for s in (*journal, *notes) if s.dawn == dawn and not kept_back(d.real, s)))
        page = f"day_{dawn}_{len(lines)}"
        if lines:
            yield PageView(page, _title(d, dawn + 1), page not in d.real.page.looked.read, lines, None, None, ())


def _title(d: Desk, day: int) -> str:
    """The third sha of main brings `day_page` for it (ruling 420)."""
    return f"{d.words.page.get('day', '').capitalize()} {day}".strip()
