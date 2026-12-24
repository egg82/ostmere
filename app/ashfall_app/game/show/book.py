"""The Book (SC51 to SC53): the chronicle, whose lines are asked for a day at a time (api/game/routes.py), the journal, the finished
cards, the notes that have been on screen, and "Waiting on you", whose rows are the questions."""
from collections.abc import Iterator

from ...economy.cards import state_of
from ...economy.stages import finished, unlisted
from ...story.questions import shown
from ..told import BookPart, PageView, PartView
from .before import kept_back
from .desk import Desk
from .names import card_name
from .said import all_spoken

TITLES = {BookPart.HAPPENED: "heading/happened", BookPart.JOURNAL: "journal", BookPart.DONE: "heading/done_cards", BookPart.NOTES: "heading/notes",
          BookPart.WAITING: "heading/waiting"}
"""The page's own word for each part that opens, in their order. The others are neutral.py's."""


def book(d: Desk) -> tuple[PartView, ...]:
    """Each part from when it has something in it, and the chronicle from the first."""
    parts = {BookPart.HAPPENED: tuple(_days(d)), BookPart.JOURNAL: tuple(_pages(d)), BookPart.DONE: tuple(_done(d)), BookPart.NOTES: tuple(_notes(d)),
             BookPart.WAITING: ()}
    there = {BookPart.HAPPENED, *(part for part, pages in parts.items() if pages), *((BookPart.WAITING,) if any(q.asked for q in shown(d.work)) else ())}
    return tuple(PartView(part, d.words.page[word], parts[part]) for part, word in TITLES.items() if part in there and word in d.words.page)


def _pages(d: Desk) -> Iterator[PageView]:
    """One for each day that something was written, in the words of that day (EN80). The hand-over's day is Day 2 (ruling 449). Its id
    counts its lines, so a page that gets one more is new again."""
    for dawn in sorted({said.dawn for said in d.real.story.journal}):
        lines = all_spoken(d, (s for s in d.real.story.journal if s.dawn == dawn and not kept_back(d.real, s)))
        page = f"day_{dawn}_{len(lines)}"
        if lines:
            yield PageView(page, _title(d, dawn + 2), page not in d.real.page.looked.read, lines, None, None, ())


def _notes(d: Desk) -> Iterator[PageView]:
    """All on one page, the newest first. It is new with each note, until it is read or every note on it has been dismissed where it stood."""
    notes = [n for n in d.real.page.notes if not kept_back(d.real, n.said)]
    page = f"notes_{len(notes)}"
    if notes:
        new = page not in d.real.page.looked.read and not all(n.dismissed for n in notes)
        yield PageView(page, d.words.page.get("heading/notes", ""), new, all_spoken(d, (n.said for n in reversed(notes))), None, None, ())


def _done(d: Desk) -> Iterator[PageView]:
    """Never new, and with no lines: what each came to is in the chronicle."""
    for card in d.catalogue.cards.values():
        if finished(state_of(d.at.town.economy, card.id), card) and not unlisted(card) and (name := card_name(d, card.id)):
            yield PageView(f"done_{card.id}", name, False, (), None, None, ())


def said_page(day: int) -> str:
    """The id of the page of what was said on `day`, as the calendar counts days."""
    return f"said_{day}"


def _days(d: Desk) -> Iterator[PageView]:
    """Never new, and with no lines: they are no part of the save."""
    for day in d.real.page.days:
        yield PageView(said_page(day), _title(d, day + 2), False, (), None, None, ())


def _title(d: Desk, day: int) -> str:
    return d.words.own.get("heading:day_page", "").replace("{n}", str(day))
