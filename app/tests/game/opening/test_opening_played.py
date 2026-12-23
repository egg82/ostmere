"""The recorded opening on the new engine: "The order of beats, finishes and lines is exact, and each time agrees to within one bar of
the card that brings it" (ruling 454), for every row of the first 4500 seconds that waits for nothing."""
from collections.abc import Iterator

import pytest

from tests.game.opening import plays
from tests.game.opening.compare import Row, compared
from tests.game.opening.player import Player, begun, catalogue, stops
from tests.game.opening.waits import MISSES, WAITS

UNTIL = 4500
OFF = {87: 3, 105: -1, 106: -1, 107: -1, 108: -1, 109: -1, 124: -1, 125: -1, 126: -1, 137: 1, 138: 1, 146: 2, 147: -1, 148: -1, 149: -1,
       151: -1, 152: -1, 153: -1, 155: -1, 156: -7, 161: -1, 162: -1, 164: -1, 165: -1, 166: -1, 167: -1, 170: -4, 171: -4, 172: -4, 173: -1,
       174: -1, 175: -1, 176: -1, 177: -1, 179: -1, 180: -1, 185: -5, 186: -5, 187: -5, 189: -4, 190: -4, 191: -25, 192: -25, 193: -4, 194: -4,
       195: -4, 196: -4, 197: -5, 198: -5, 199: -5, 200: -5, 201: -5, 202: -5, 203: -5, 204: -5, 205: -5, 206: -5, 207: -1, 210: -1, 211: -1}
"""Seconds that a row comes late, by its number in the recording. Every other row comes at its own second. The bar of 156 is full on main at
508: it tells a finish of a card with no cap at its next event, here 512 (its loop/schedule.py, `_completion_events`)."""


PARTS = (64, 160, 320, 420, 512, 780, 1050, 1320, 1590, 1720, 1860, 2130, 2400, 2670, 2940, 3210, 3480, 3750, 4020, 4196, UNTIL)
"""Where the play is cut into parts that take about as long as each other: its first minute has the most taps."""


def acts(after: int, to: int) -> Iterator[Row]:
    return (r for r in plays.rows("base") if r["kind"] == "act" and after < r["at"] <= to)


def part(n: int) -> object:
    """The play goes on from one fixture to the next."""
    @pytest.fixture(scope="session", name=NAMES[n])
    def played(request: pytest.FixtureRequest) -> Player:
        player: Player = request.getfixturevalue(NAMES[n - 1]) if n else begun(catalogue()[0])
        stops(player, acts(PARTS[n - 1] if n else -1, PARTS[n]), PARTS[n])
        return player
    return played


NAMES = tuple(f"played_to_{to}" for to in PARTS)
globals().update({f"_{name}": part(n) for n, name in enumerate(NAMES)})
in_parts = pytest.mark.usefixtures(*NAMES)
"""Each test names them all in order, since the time gate times each shared fixture by itself."""


@pytest.fixture(scope="session")
def player(request: pytest.FixtureRequest) -> Player:
    return request.getfixturevalue(NAMES[-1])


@pytest.fixture(scope="session")
def beside(player: Player) -> list[Row]:
    return compared(plays.rows("base"), player.seen, UNTIL)


def held(rows: list[Row]) -> list[Row]:
    return [r for r in rows if not r["waits"]]


@in_parts
@pytest.mark.timeout(60)
def test_every_row_that_waits_for_nothing_comes_in_order_and_within_its_bar(beside: list[Row]) -> None:
    rows = held(beside)
    assert len(rows) == 190 and [r["n"] for r in rows if r["played"] is None] == []
    assert [r["played"] for r in rows] == sorted(r["played"] for r in rows)
    assert [r["n"] for r in rows if abs(r["off"]) > r["bar"]] == []


@in_parts
@pytest.mark.timeout(60)
def test_no_row_has_moved(beside: list[Row]) -> None:
    assert {r["n"]: r["off"] for r in held(beside) if r["off"]} == OFF


@in_parts
@pytest.mark.timeout(60)
def test_a_row_that_misses_for_a_known_reason_misses_by_as_much_as_it_says(beside: list[Row]) -> None:
    assert {r["n"]: r["off"] for r in beside if r["n"] in MISSES} == {n: off for n, (off, _) in MISSES.items()}


@in_parts
@pytest.mark.timeout(60)
def test_the_card_that_ends_at_300_is_told_before_what_opens_with_it_and_no_bar_is_full_yet(player: Player) -> None:
    then = [r["id"] for r in player.seen if r["at"] == 300]
    assert then.index("knap_edge") < then.index("l_knap_2") < then.index("l_retire")
    assert "t_stack" not in then


def test_every_reason_to_wait_is_for_a_row_that_was_recorded() -> None:
    assert set(WAITS) <= {(r["kind"], r["id"]) for r in plays.rows("base")}
