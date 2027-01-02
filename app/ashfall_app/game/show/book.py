"""The Book (SC51 to SC53): the chronicle, whose lines are asked for a day at a time (api/game/routes.py), the journal, the finished
cards and the town's long work over them, the people, the notes that have been on screen, and "Waiting on you", whose rows are the questions."""
from collections.abc import Iterator, Mapping
from fractions import Fraction
from hashlib import sha256

from ...design.ids import LONG_WORK, LONG_WORK_ROWS, BeatId
from ...design.parts.marks import PageMark
from ...design.records import Slot
from ...design.saying.versions import versions
from ...design.until_change.same import Same
from ...engine.core.ids import LineKey
from ...story.questions import shown
from ...story.state import Said
from ..views.book import BookPart, PageView, PartView
from ..views.notes import NoteSpoken
from .before import kept_back
from .desk import Desk
from .leads import OnScreen
from .places.done import done
from .people import people, said_page
from .said import all_spoken, note_leads

TITLES = {BookPart.HAPPENED: "heading/happened", BookPart.JOURNAL: "heading/journal_pages", BookPart.PEOPLE: "heading/people",
          BookPart.NOTES: "heading/notes", BookPart.WAITING: "heading/waiting_part",
          BookPart.DONE: "heading/done_cards", BookPart.LONG_WORK: "heading/long_work"}
"""The page's own word for each part that opens, in their order. The long work's is the heading over it in "Done", not a part of its own."""

RATES = {PageMark.BLOOD: Fraction(1), PageMark.SOOT: Fraction(9, 10), PageMark.WATER: Fraction(9, 10), PageMark.MUD: Fraction(9, 10),
         PageMark.SMUDGE: Fraction(3, 10), PageMark.INK: Fraction(3, 10)}
PAGE_MARKS = 2
INK_AFTER = BeatId("reading_on")
"""A page of a day after the one it was seen on has ink where an earlier one has a smudge."""


def book(d: Desk, on: OnScreen) -> tuple[PartView, ...]:
    """Each part from when it has something in it, and the chronicle and journal from the first."""
    parts = {BookPart.HAPPENED: tuple(_days(d)), BookPart.JOURNAL: tuple(_pages(d)), BookPart.DONE: tuple(_done(d)),
             BookPart.PEOPLE: tuple(people(d)), BookPart.NOTES: tuple(_notes(d, on)), BookPart.WAITING: (), BookPart.LONG_WORK: tuple(_long_work(d))}
    there = {BookPart.HAPPENED, BookPart.JOURNAL, *(part for part, pages in parts.items() if pages), *((BookPart.WAITING,) if any(q.asked for q in shown(d.work)) else ()),
             *((BookPart.DONE,) if parts[BookPart.LONG_WORK] else ())}
    return tuple(PartView(part, d.words.page[word], parts[part]) for part, word in TITLES.items() if part in there and word in d.words.page)


def _pages(d: Desk) -> Iterator[PageView]:
    """One for each day that something was written, in the words of that day (EN80). The hand-over's day is Day 2 (ruling 449). Its id
    counts its lines, so a page that gets one more is new again."""
    for dawn in sorted({said.dawn for said in d.real.story.journal}):
        lines = all_spoken(d, (s for s in d.real.story.journal if s.dawn == dawn and not kept_back(d.real, s)))
        page = f"day_{dawn}_{len(lines)}"
        if lines:
            yield PageView(page, _title(d, dawn + 2), page not in d.real.page.looked.read, lines, None, None, (), stains=page_marks(d, dawn))


_MARKS = Same[Mapping[LineKey, PageMark]](keeps=2)


def page_marks(d: Desk, dawn: int) -> tuple[PageMark, ...]:
    """A journal page's marks (design 84): a line's `mark`, drawn by the roll of the town, the day and the kind, and on a page
    whose first line brings none, sometimes the charcoal's own. Nothing is kept: the same save draws the same. The first line alone says whether the page is one with no mark, so that a day that gets another line loses none."""
    day = [said for said in d.real.story.journal if said.dawn == dawn]
    authored = _MARKS.of(d.catalogue, lambda: {x.id: PageMark(x.mark.value) for x in d.catalogue.lines.get(Slot.JOURNAL, ()) if x.mark})

    def drawn(mark: PageMark) -> bool:
        number = int.from_bytes(sha256(f"{d.real.seed}:{dawn}:{mark.value}:mark".encode()).digest()[:8])
        return Fraction(number, 2 ** 64) < RATES[mark]

    own = dict.fromkeys(mark for said in day if not kept_back(d.real, said) and (mark := authored.get(said.line)) and drawn(mark))
    first = authored.get(day[0].line)
    if first is None or not drawn(first):
        seen = d.real.story.seen.get(INK_AFTER)
        plain = PageMark.SMUDGE if seen is None or dawn <= seen.dawn else PageMark.INK
        if drawn(plain):
            return (plain, *own)[:PAGE_MARKS]
    return tuple(own)[:PAGE_MARKS]


def _notes(d: Desk, on: OnScreen) -> Iterator[PageView]:
    """All on one page, the newest first. Never new: each was shown beside its thing, and the Book's mark counts what is there to read."""
    notes = [n for n in d.real.page.notes if not kept_back(d.real, n.said)]
    page = f"notes_{len(notes)}"
    if notes:
        lines = tuple(NoteSpoken(**vars(s), leads=note_leads(d, s.line, on)) for s in all_spoken(d, (n.said for n in reversed(notes))))
        yield PageView(page, d.words.page.get("heading/notes", ""), False, lines, None, None, ())


def _done(d: Desk) -> Iterator[PageView]:
    """Never new, and with no lines: what each came to is in the chronicle."""
    for card, name in done(d):
        yield PageView(f"done_{card.id}", name, False, (), None, None, ())


def _long_work(d: Desk) -> Iterator[PageView]:
    """One page, never new, with a line for each row that has one: the first of the row's lines that holds, the latest
    stretch's looked at first (format.md, `long_work:<row>`)."""
    held = (line for row in LONG_WORK_ROWS for line in versions(d.catalogue, f"{LONG_WORK}{row}", d.facts)[:1])
    lines = all_spoken(d, (Said(line.id, d.text(line), 0) for line in held))
    if lines:
        yield PageView("long_work", d.words.page.get("heading/long_work", ""), False, lines, None, None, ())


def _days(d: Desk) -> Iterator[PageView]:
    """Never new, and with no lines: they are no part of the save."""
    for day in d.real.page.days:
        yield PageView(said_page(day), _title(d, day + 2), False, (), None, None, (), day_number=day + 2)


def _title(d: Desk, day: int) -> str:
    return d.words.own.get("heading:day_page", "").replace("{n}", str(day))
