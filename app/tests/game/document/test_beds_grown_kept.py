"""A town that saw the turn into the Still before the sheets had it set `beds_grown` has it set as it is loaded (829)."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import BeatId, StateId
from ashfall_app.game.api import new_save
from ashfall_app.game.joint import settled
from ashfall_app.game.known import Seam
from ashfall_app.story.state import Since
from tests.economy.small import HOUR
from tests.story.conftest import made

__all__ = ["made"]


@pytest.mark.parametrize(("turned", "kept"), [(False, None), (True, True)])
def test_a_save_past_the_turn_has_the_late_beds_grown(made: Catalogue, turned: bool, kept: bool | None) -> None:
    save = new_save(made, 7, 20 * HOUR)
    if turned:
        save = replace(save, story=replace(save.story, seen={**save.story.seen, BeatId("still_turn"): Since(0, 0)}))
    assert settled(save, made, Seam()).story.states.get(StateId("beds_grown")) is kept
