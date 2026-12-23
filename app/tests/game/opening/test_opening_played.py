"""The recorded opening on the new engine: "The order of beats, finishes and lines is exact, and each time agrees to within one bar of
the card that brings it" (ruling 454), for every row of the first 512 seconds that waits for nothing."""
from collections.abc import Iterator

import pytest

from tests.game.opening import plays
from tests.game.opening.compare import Row, compared
from tests.game.opening.player import Player, begun, catalogue, stops
from tests.game.opening.waits import WAITS

UNTIL = 512
OFF = {74: 1, 75: 1, 76: 1, 88: -1, 89: -1, 90: -2, 91: -2, 92: -2, 107: -1, 108: -1, 109: -1, 126: -1}
"""Seconds that a row comes late, by its number in the recording. Every other row comes at its own second."""


HALF = UNTIL // 2


def acts(after: int, to: int) -> Iterator[Row]:
    return (r for r in plays.rows("base") if r["kind"] == "act" and after < r["at"] <= to)


@pytest.fixture(scope="session")
def halfway() -> Player:
    """A fixture of its own, which each test names first: the time gate times each shared fixture by itself."""
    player = begun(catalogue()[0])
    stops(player, acts(-1, HALF), HALF)
    return player


@pytest.fixture(scope="session")
def beside(halfway: Player) -> list[Row]:
    stops(halfway, acts(HALF, UNTIL), UNTIL)
    return compared(plays.rows("base"), halfway.seen, UNTIL)


def held(rows: list[Row]) -> list[Row]:
    return [r for r in rows if not r["waits"]]


@pytest.mark.timeout(60)
def test_every_row_that_waits_for_nothing_comes_in_order_and_within_its_bar(halfway: Player, beside: list[Row]) -> None:
    rows = held(beside)
    assert len(rows) == 66 and [r["n"] for r in rows if r["played"] is None] == []
    assert [r["played"] for r in rows] == sorted(r["played"] for r in rows)
    assert [r["n"] for r in rows if abs(r["off"]) > r["bar"]] == []


@pytest.mark.timeout(60)
def test_no_row_has_moved(halfway: Player, beside: list[Row]) -> None:
    assert {r["n"]: r["off"] for r in held(beside) if r["off"]} == OFF


def test_every_reason_to_wait_is_for_a_row_that_was_recorded() -> None:
    assert set(WAITS) <= {(r["kind"], r["id"]) for r in plays.rows("base")} | {("opens", "camp")}
