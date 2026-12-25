"""A player who gathers and cooks by turns while away, and something turns on the way: the same save as with nothing reused.
Each test first says that the thing happened, and that instants on both sides of it were reused."""
from fractions import Fraction

import pytest

from ashfall_app.economy.cards import state_of
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.save import Save
from tests.game.stops.cooking import FORAGING, POT, SPAN, around, at_dusk, away, crossing_a_mark, learning, over_a_line, running_out


def held(save: Save, store: str) -> Fraction:
    town = save.economy
    return Fraction(town.stores[StoreId(store)].start_value, QUANTITY_SCALE)


def pots(save: Save) -> int:
    return state_of(save.economy, POT).stage


def test_a_mark_that_a_condition_reads_is_crossed_in_the_middle_of_a_round(monkeypatch: pytest.MonkeyPatch) -> None:
    """The warmth falls through its mark at 402 s, whatever the hands do, and wood is burnt only from then on."""
    made, save = crossing_a_mark()
    gone = away(monkeypatch, save, made)
    assert held(gone.save, "wood") == 100 - Fraction(SPAN - 402, 60)
    assert around(gone, 402)


def test_dusk_falls_inside_a_round(monkeypatch: pytest.MonkeyPatch) -> None:
    """Oil is burnt from dusk, at 401 s."""
    made, save = at_dusk()
    assert save.economy.dusk == 401
    gone = away(monkeypatch, save, made)
    assert held(gone.save, "lamp_nights") < 50
    assert around(gone, 401)


def test_a_rules_line_on_a_store_lies_between_two_rounds(monkeypatch: pytest.MonkeyPatch) -> None:
    """Broth comes seven at a time, so it is never at the hundred where the rule comes on."""
    made, save = over_a_line()
    gone = away(monkeypatch, save, made)
    assert pots(gone.save) == 15 and held(gone.save, "wood") > 0
    assert len(gone.passed_over) > 5


def test_a_store_of_the_round_runs_out(monkeypatch: pytest.MonkeyPatch) -> None:
    made, save = running_out()
    gone = away(monkeypatch, save, made)
    assert held(gone.save, "salt") == 0 and pots(gone.save) == 20 and held(gone.save, "roots") > 6
    assert len(gone.passed_over) > 5


def test_a_skill_reaches_its_next_level(monkeypatch: pytest.MonkeyPatch) -> None:
    """A level makes the digging quicker, so it is in the count of pots too."""
    made, save = learning()
    gone = away(monkeypatch, save, made)
    assert gone.save.economy.skills[FORAGING].work.start_value > 379, "the second of its levels is at 4 of 19 parts of half an hour"
    assert around(gone, 480)
