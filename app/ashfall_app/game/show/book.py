"""The Book (SC51 to SC53): the journal, with the notes that have been on screen; "What happened", whose lines are asked for a day at a
time (api/game/routes.py); and "Waiting on you", whose rows are the questions."""
from collections.abc import Iterator

from ..told import BookPart, PageView, PartView
from .before import kept_back
from .desk import Desk
from .said import all_spoken

TITLES = {BookPart.JOURNAL: "journal", BookPart.HAPPENED: "heading/happened", BookPart.WAITING: "heading/waiting"}
"""The page's own word for each part that opens. The others are neutral.py's."""


def book(d: Desk) -> tuple[PartView, ...]:
    parts = {BookPart.JOURNAL: tuple(_pages(d)), BookPart.HAPPENED: tuple(_days(d)), BookPart.WAITING: ()}
    return tuple(PartView(part, d.words.page[word], parts[part]) for part, word in TITLES.items() if word in d.words.page)


def _pages(d: Desk) -> Iterator[PageView]:
    """One for each day that something was written or noted, in the words of that day (EN80): what was written first, then the notes.
    The hand-over's day is Day 2 (ruling 449). Its id counts its lines, so a page that gets one more is new again."""
    journal, notes = d.real.story.journal, tuple(n.said for n in d.real.page.notes)
    for dawn in sorted({said.dawn for said in (*journal, *notes)}):
        lines = all_spoken(d, (s for s in (*journal, *notes) if s.dawn == dawn and not kept_back(d.real, s)))
        page = f"day_{dawn}_{len(lines)}"
        if lines:
            yield PageView(page, _title(d, dawn + 2), page not in d.real.page.looked.read, lines, None, None, ())


def said_page(day: int) -> str:
    """The id of the page of what was said on `day`, as the calendar counts days."""
    return f"said_{day}"


def _days(d: Desk) -> Iterator[PageView]:
    """Never new, and with no lines: they are no part of the save."""
    for day in d.real.page.days:
        yield PageView(said_page(day), _title(d, day + 2), False, (), None, None, ())


def _title(d: Desk, day: int) -> str:
    return d.words.own.get("heading:day_page", "").replace("{n}", str(day))
