"""A journal page's marks (design 84): what its lines' `mark` draws, and on a page with none, sometimes the charcoal's own."""
from dataclasses import replace

from ashfall_app.design.ids import BeatId
from ashfall_app.design.records import Line, LineMark, Slot
from ashfall_app.engine.core.ids import LineKey
from ashfall_app.game.api import new_save, view
from ashfall_app.game.views.book import BookPart, PageMark
from ashfall_app.story.state import Said, Since
from tests.saves.towns.conftest import GAME
from tests.game.shown.told.test_book_parts import MADE
from tests.story.small import line

PLAIN = ("plain", "plain_too")
MARKED = {"cut": LineMark.BLOOD, "cut_again": LineMark.BLOOD, "ash": LineMark.SOOT, "rain": LineMark.WATER, "clay": LineMark.MUD}
JOURNAL: tuple[Line, ...] = (*(line(n, Slot.JOURNAL, i) for i, n in enumerate(PLAIN)),
                             *(replace(line(n, Slot.JOURNAL, i + 2), mark=m) for i, (n, m) in enumerate(MARKED.items())))
MARKING = replace(MADE, lines={**GAME.lines, Slot.JOURNAL: JOURNAL})
DAYS = range(2000)
"""Enough pages for a rate to show."""


def marks(*written: str, days: range = range(5, 6), seed: int = 1, reading: int | None = None) -> list[tuple[PageMark, ...]]:
    """The marks of each day's page, where every one of `days` had `written`, in that order."""
    save = new_save(MARKING, seed, 40_000)
    seen = {} if reading is None else {BeatId("reading_on"): Since(reading, 0)}
    journal = tuple(Said(LineKey(n), n, day) for day in days for n in written)
    story = replace(save.story, journal=journal, seen={**save.story.seen, **seen})
    [part] = [p for p in view(replace(save, story=story), MARKING).book if p.part is BookPart.JOURNAL]
    return [page.stains for page in part.pages]


def share(pages: list[tuple[PageMark, ...]], mark: PageMark) -> float:
    return sum(mark in page for page in pages) / len(pages)


def test_blood_is_always_drawn_and_the_rest_nine_times_in_ten():
    assert share(marks("cut", days=DAYS), PageMark.BLOOD) == 1
    for name, mark in (("ash", PageMark.SOOT), ("rain", PageMark.WATER), ("clay", PageMark.MUD)):
        assert 0.87 < share(marks(name, days=DAYS), mark) < 0.93


def test_a_page_has_two_marks_at_most_and_each_kind_once():
    assert marks("cut", "cut_again") == [(PageMark.BLOOD,)]
    assert all(len(page) <= 2 for page in marks("plain", "cut", "ash", "rain", "clay", days=DAYS))


def test_a_page_with_no_mark_is_smudged_three_times_in_ten():
    pages = marks("plain", days=DAYS)
    assert 0.27 < share(pages, PageMark.SMUDGE) < 0.33
    assert {m for page in pages for m in page} == {PageMark.SMUDGE}


def test_ink_takes_over_the_day_after_the_reading_and_an_earlier_page_keeps_its_smudge():
    before, after = marks("plain", days=DAYS), marks("plain", days=DAYS, reading=999)
    assert after[:1000] == before[:1000]
    assert {m for page in after[1000:] for m in page} == {PageMark.INK}
    assert 0.27 < share(after[1000:], PageMark.INK) < 0.33


def test_a_page_keeps_its_marks_when_its_day_gets_another_line():
    first, then = marks("plain", days=DAYS), marks("plain", "cut", days=DAYS)
    assert all(set(a) <= set(b) for a, b in zip(first, then, strict=True))


def test_the_roll_is_the_towns_own():
    assert marks("plain", days=DAYS, seed=1) == marks("plain", days=DAYS, seed=1)
    assert marks("plain", days=DAYS, seed=1) != marks("plain", days=DAYS, seed=2)
