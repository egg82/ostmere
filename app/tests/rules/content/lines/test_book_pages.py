"""D-218 and D-254: while `book_given` holds, one page is told a story day: four on the still's clock at 96 to 168
(week four), seven on the drift's at 528 to 672 (week five), six on the clear's at 534 to 654 (week six), each a day
apart; a save without it is told none. The shipped page triggers run alone on the shipped rules, with the season's turn
and the book given at fixed hours (both machinery here, not under test), so nothing else in the content can tell or
block one."""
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
SEASONS = {
    "still": ("t_still_clock", {f"t_book_{k}": 96 + 24 * (k - 1) for k in range(1, 5)}),
    "drift": ("t_drift_clock", {f"t_book_{k}": 528 + 24 * (k - 5) for k in range(5, 12)}),
    "clear": ("t_clear_clock", {f"t_book_{k}": 534 + 24 * (k - 12) for k in range(12, 18)}),
}
"""Each season: the trigger that starts its clock, and each page's trigger with its hour on that clock (D-218, D-254)."""


def _rules(season: str, book_at: int | None) -> Rules:
    clock_id, pages_at = SEASONS[season]
    full = opening_rules()
    pages = tuple(t for t in full.triggers if t.id in pages_at)
    clock = tuple(t for t in full.triggers if t.id == clock_id)
    assert len(pages) == len(pages_at) and len(clock) == 1
    turn = TriggerDef(TriggerId("t_test_turn"), AfterTime(TURN_S),
                      Outcome(unlocks=(Unlock(UnlockKind.FEATURE, season),)))
    given = () if book_at is None else (TriggerDef(TriggerId("t_test_book"), AfterTime(book_at),
                                                   Outcome(unlocks=(Unlock(UnlockKind.FEATURE, "book_given"),))),)
    return replace(full, triggers=(turn, *given, *clock, *pages))


def _told(season: str, rules: Rules) -> list[int]:
    """The times the pages' lines were told, across the whole range and two days past it."""
    pages_at = SEASONS[season][1]
    keys = {k for t in rules.triggers if t.id in pages_at for k in t.outcome.lines}
    assert len(keys) == len(pages_at), "each page tells its own line"
    step = advance_logged(new_save(rules), rules, TURN_S + (max(pages_at.values()) + 48) * HOUR)
    return [line.time for line in step.lines if line.key in keys]


@pytest.fixture(scope="module", params=SEASONS)
def season(request: pytest.FixtureRequest) -> str:
    return request.param


@pytest.fixture(scope="module")
def given(season: str) -> list[int]:
    return _told(season, _rules(season, TURN_S - DAY))


def test_a_save_holding_the_book_is_told_each_page_at_its_hour(season: str, given: list[int]):
    assert given == [TURN_S + v * HOUR for v in sorted(SEASONS[season][1].values())]


def test_a_save_holding_the_book_is_told_one_page_a_story_day(season: str, given: list[int]):
    days = [t // DAY for t in given]
    assert len(days) == len(SEASONS[season][1]) and days == list(range(days[0], days[0] + len(days)))


def test_a_save_without_the_book_is_told_none(season: str):
    assert _told(season, _rules(season, None)) == []
