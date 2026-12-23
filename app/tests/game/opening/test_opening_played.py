"""The recorded opening on the new engine: "The order of beats, finishes and lines is exact, and each time agrees to within one bar of
the card that brings it" (ruling 454), for every row of the first 512 seconds that waits for nothing."""
from collections.abc import Iterator

import pytest

from tests.game.opening import plays
from tests.game.opening.compare import Row, compared
from tests.game.opening.player import Player, begun, catalogue, stops
from tests.game.opening.waits import WAITS

UNTIL = 512
OFF = {74: 1, 75: 1, 76: 1, 87: 3, 107: -1, 108: -1, 109: -1, 126: -1, 137: 1, 138: 1, 146: 2, 147: -1, 148: -1,
       151: -1, 152: -1, 153: -1, 161: -1, 162: -1, 165: -1}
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
    assert len(rows) == 91 and [r["n"] for r in rows if r["played"] is None] == []
    assert [r["played"] for r in rows] == sorted(r["played"] for r in rows)
    assert [r["n"] for r in rows if abs(r["off"]) > r["bar"]] == []


@pytest.mark.timeout(60)
def test_no_row_has_moved(halfway: Player, beside: list[Row]) -> None:
    assert {r["n"]: r["off"] for r in held(beside) if r["off"]} == OFF


@pytest.mark.timeout(60)
def test_the_card_that_ends_at_300_is_told_before_the_line_that_opens_with_it(halfway: Player, beside: list[Row]) -> None:
    assert beside
    then = [r["id"] for r in halfway.seen if r["at"] == 300]
    assert then.index("knap_edge") < then.index("l_knap_2") < then.index("l_retire") < then.index("t_stack") < then.index("l_stack")


def test_every_reason_to_wait_is_for_a_row_that_was_recorded() -> None:
    assert set(WAITS) <= {(r["kind"], r["id"]) for r in plays.rows("base")}
