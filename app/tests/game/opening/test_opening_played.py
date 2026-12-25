"""The recorded opening on the new engine: "The order of beats, finishes and lines is exact, and each time agrees to within one bar of
the card that brings it" (ruling 454), for every row of the first 4500 seconds that waits for nothing."""
from collections.abc import Iterator

import pytest

from tests.design.opening.rewritten import CUT
from tests.game.opening import plays
from tests.game.opening.compare import Row, compared
from tests.game.opening.player import Player, begun, catalogue, stops
from tests.game.opening.waits import MISSES, WAITS

UNTIL = 4500
OFF = {87: 3, 105: -1, 106: -1, 107: -1, 108: -1, 109: -1, 124: -1, 125: -1, 126: -1, 137: 1, 138: 1, 146: 3, 156: -4, 170: -3, 171: -3,
       172: -3, 185: -3, 186: -3, 187: -3, 189: -3, 190: -3, 191: -1, 192: -1, 193: -3, 194: -3, 195: -3, 196: -3, 197: -3, 198: -3,
       199: -3, 200: -3, 201: -3, 202: -3, 203: -3, 204: -3, 205: -3, 206: -3, 258: 2}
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
    said = [r for r in rows if r["id"] not in CUT]
    assert len(rows) == 196 and [r["n"] for r in said if r["played"] is None] == []
    assert [r["n"] for r in rows if r["played"] is None] == [278]   # a line that is cut (tests/design/opening/rewritten.py)
    assert [r["played"] for r in said] == sorted(r["played"] for r in said)
    assert [r["n"] for r in said if abs(r["off"]) > r["bar"]] == []


@in_parts
@pytest.mark.timeout(60)
def test_no_row_has_moved(beside: list[Row]) -> None:
    assert {r["n"]: r["off"] for r in held(beside) if r["off"]} == OFF


@in_parts
@pytest.mark.timeout(60)
def test_a_row_that_misses_for_a_known_reason_misses_by_as_much_as_it_says(beside: list[Row]) -> None:
    """Those that were recorded by `UNTIL`."""
    recorded = {r["n"] for r in plays.rows("base") if r["at"] <= UNTIL}
    assert {r["n"]: r["off"] for r in beside if r["n"] in MISSES} == {n: off for n, (off, _) in MISSES.items() if n in recorded}


@in_parts
@pytest.mark.timeout(60)
def test_the_card_that_ends_at_300_is_told_before_what_opens_with_it_and_no_bar_is_full_yet(player: Player) -> None:
    then = [r["id"] for r in player.seen if r["at"] == 300]
    assert then.index("knap_edge") < then.index("l_knap_2") < then.index("l_retire")
    assert "t_stack" not in then


def test_every_reason_to_wait_is_for_a_row_that_was_recorded() -> None:
    assert set(WAITS) <= {(r["kind"], r["id"]) for r in plays.rows("base")}
