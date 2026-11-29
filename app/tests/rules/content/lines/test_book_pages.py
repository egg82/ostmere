"""D-218: while `book_given` holds, one page is told a story day, on the season's clock at 528 to 672 a day apart; a
save without it is told none. The shipped page triggers run alone on the shipped rules, with the season's turn and the
book given at fixed hours (both machinery here, not under test), so nothing else in the content can tell or block one."""
from dataclasses import replace

import pytest

from ashfall_app.engine import (
    AfterTime, Outcome, Rules, TriggerDef, TriggerId, Unlock, UnlockKind, advance_logged, new_save,
)
from tests.rules.play.playthrough import opening_rules

HOUR = 3600
DAY = 24 * HOUR
TURN_S = 168 * HOUR
"""When the season's clock starts; any hour before the book's first page would do."""
PAGES = {f"t_book_{k}": 528 + 24 * (k - 5) for k in range(5, 12)}
"""Each page's trigger and its hour on the season's clock (D-218)."""
END_S = TURN_S + (max(PAGES.values()) + 48) * HOUR


def _rules(book_at: int | None) -> Rules:
    full = opening_rules()
    pages = tuple(t for t in full.triggers if t.id in PAGES)
    clock = tuple(t for t in full.triggers if t.id == "t_drift_clock")
    assert len(pages) == len(PAGES) and len(clock) == 1
    turn = TriggerDef(TriggerId("t_test_turn"), AfterTime(TURN_S),
                      Outcome(unlocks=(Unlock(UnlockKind.FEATURE, "drift"),)))
    given = () if book_at is None else (TriggerDef(TriggerId("t_test_book"), AfterTime(book_at),
                                                   Outcome(unlocks=(Unlock(UnlockKind.FEATURE, "book_given"),))),)
    return replace(full, triggers=(turn, *given, *clock, *pages))


def _told(rules: Rules) -> list[int]:
    """The times the pages' lines were told, across the whole range and two days past it."""
    keys = {k for t in rules.triggers if t.id in PAGES for k in t.outcome.lines}
    assert len(keys) == len(PAGES), "each page tells its own line"
    step = advance_logged(new_save(rules), rules, END_S)
    return [line.time for line in step.lines if line.key in keys]


@pytest.fixture(scope="module")
def given() -> list[int]:
    return _told(_rules(TURN_S - DAY))


def test_a_save_holding_the_book_is_told_each_page_at_its_hour(given: list[int]):
    assert given == [TURN_S + v * HOUR for v in sorted(PAGES.values())]


def test_a_save_holding_the_book_is_told_one_page_a_story_day(given: list[int]):
    days = [t // DAY for t in given]
    assert len(days) == len(PAGES) and days == list(range(days[0], days[0] + len(PAGES)))


def test_a_save_without_the_book_is_told_none():
    assert _told(_rules(None)) == []
