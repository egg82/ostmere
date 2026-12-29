"""Rows of the recorded opening past the part that is played whole, each from a save kept shortly before it (`stretches.py`)."""
import pytest

from tests.game.opening.late.stretches import STRETCHES, played

OFF = {9200: {309: -53, 310: -53}, 14480: {364: 0, 365: 0}, 14900: {369: 29}, 19450: {411: 0}}
"""Seconds that a row comes late, by its number: the rows each stretch is played for."""


@pytest.mark.parametrize(("start", "to"), STRETCHES)
def test_a_late_row_comes_when_it_did(start: int, to: int) -> None:
    rows = played(start, to)
    assert {r["n"]: r["off"] for r in rows if r["n"] in OFF[start]} == OFF[start]
    assert [r["n"] for r in rows if not r["waits"] and (r["played"] is None or abs(r["off"]) > r["bar"])] == []
