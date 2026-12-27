"""SC43: a mix of the player's stops in the middle of an absence. The settled towns from before it are used up to then and not after, new ones
are used from there on, and the save is the one that settling every stop anew leaves."""
import pytest

from ashfall_app.economy.hands.mixes import retired_in
from ashfall_app.engine.core.ids import MixId
from ashfall_app.game import api
from tests.game.stops.checked import check_every_reuse
from tests.game.stops.cooking import DIG, SPAN, STOPS, a_mix_that_stops, around, away
from tests.game.stops.test_a_place_taken import town_of


def test_a_settled_town_is_used_on_both_sides_of_a_stop_and_changes_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    made, save = a_mix_that_stops()
    start, mine = save.economy.time, MixId("both")
    assert not retired_in(town_of(save, made), mine)
    gone = away(monkeypatch, save, made)
    assert retired_in(town_of(gone.save, made), mine) == (DIG,)
    assert around(gone, start + STOPS), gone.passed_over
    checked = check_every_reuse(monkeypatch)
    api.advance(save, made, SPAN)
    assert checked["town"] >= 30 and checked["still"]
