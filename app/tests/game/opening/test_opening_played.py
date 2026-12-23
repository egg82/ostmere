"""The recorded opening on the new engine: "The order of beats, finishes and lines is exact, and each time agrees to within one bar of
the card that brings it" (ruling 454), for every row of the first 1050 seconds that waits for nothing."""
from collections.abc import Iterator

import pytest

from tests.game.opening import plays
from tests.game.opening.compare import Row, compared
from tests.game.opening.player import Player, begun, catalogue, stops
from tests.game.opening.waits import WAITS

UNTIL = 1050
OFF = {87: 3, 105: -1, 106: -1, 107: -1, 108: -1, 109: -1, 124: -1, 125: -1, 126: -1, 137: 1, 138: 1, 146: 2, 147: -1, 148: -1, 149: -1,
       151: -1, 152: -1, 153: -1, 155: -1, 156: -7, 161: -1, 162: -1, 164: -1, 165: -1, 166: -1, 167: -1, 170: -10, 171: -10, 172: -10, 173: -1, 174: -1, 175: -1, 176: -1, 177: -1,
       179: -1, 180: -1, 185: -11, 186: -11, 187: -11, 189: 6, 190: 6}
"""Seconds that a row comes late, by its number in the recording. Every other row comes at its own second. The bar of 156 is full on main at
508: it tells a finish of a card with no cap at its next event, here 512 (its loop/schedule.py, `_completion_events`)."""


PARTS = (64, 160, 320, 512, 780, UNTIL)
"""Where the play is cut into parts that take about as long as each other: its first minute has the most taps."""


def acts(after: int, to: int) -> Iterator[Row]:
    return (r for r in plays.rows("base") if r["kind"] == "act" and after < r["at"] <= to)


@pytest.fixture(scope="session")
def first() -> Player:
    """The play goes on from one fixture to the next. Each test names them all in order, since the time gate times each shared fixture by
    itself."""
    player = begun(catalogue()[0])
    stops(player, acts(-1, PARTS[0]), PARTS[0])
    return player


@pytest.fixture(scope="session")
def second(first: Player) -> Player:
    stops(first, acts(PARTS[0], PARTS[1]), PARTS[1])
    return first


@pytest.fixture(scope="session")
def third(second: Player) -> Player:
    stops(second, acts(PARTS[1], PARTS[2]), PARTS[2])
    return second


@pytest.fixture(scope="session")
def fourth(third: Player) -> Player:
    stops(third, acts(PARTS[2], PARTS[3]), PARTS[3])
    return third


@pytest.fixture(scope="session")
def fifth(fourth: Player) -> Player:
    stops(fourth, acts(PARTS[3], PARTS[4]), PARTS[4])
    return fourth


@pytest.fixture(scope="session")
def beside(fifth: Player) -> list[Row]:
    stops(fifth, acts(PARTS[4], UNTIL), UNTIL)
    return compared(plays.rows("base"), fifth.seen, UNTIL)


def held(rows: list[Row]) -> list[Row]:
    return [r for r in rows if not r["waits"]]


@pytest.mark.timeout(60)
def test_every_row_that_waits_for_nothing_comes_in_order_and_within_its_bar(first: Player, second: Player, third: Player, fourth: Player, fifth: Player, beside: list[Row]) -> None:
    rows = held(beside)
    assert len(rows) == 130 and [r["n"] for r in rows if r["played"] is None] == []
    assert [r["played"] for r in rows] == sorted(r["played"] for r in rows)
    assert [r["n"] for r in rows if abs(r["off"]) > r["bar"]] == []


@pytest.mark.timeout(60)
def test_no_row_has_moved(first: Player, second: Player, third: Player, fourth: Player, fifth: Player, beside: list[Row]) -> None:
    assert {r["n"]: r["off"] for r in held(beside) if r["off"]} == OFF


@pytest.mark.timeout(60)
def test_the_card_that_ends_at_300_is_told_before_what_opens_with_it_and_no_bar_is_full_yet(first: Player, second: Player, third: Player, fourth: Player, fifth: Player, beside: list[Row]) -> None:
    assert beside
    then = [r["id"] for r in third.seen if r["at"] == 300]
    assert then.index("knap_edge") < then.index("l_knap_2") < then.index("l_retire")
    assert "t_stack" not in then


def test_every_reason_to_wait_is_for_a_row_that_was_recorded() -> None:
    assert set(WAITS) <= {(r["kind"], r["id"]) for r in plays.rows("base")}
