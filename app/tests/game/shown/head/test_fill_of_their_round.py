"""854, 864: a bar shows who is at work now. The player's round while their hands are on the job, the others' from empty once they leave it, and
what is left of the player's, standing, when nobody is on it. Each view's bar is where the last one's was going, but at an end and at a tap."""

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.engine.core.ids import CardId
from ashfall_app.economy.state import CardShare
from ashfall_app.game.actions import SaveMix
from ashfall_app.game.save import Save
from tests.game.taps.test_tap_a_round import MIX, did, later, made, shown, town, whole

__all__ = ["made", "town", "whole"]

ROOTS = "dig_roots"
"""Somebody who isn't the player has it in her day, all through these."""
def bar(save: Save, made: Catalogue, card: str = ROOTS) -> tuple[int, int]:
    """Where the tile's bar stands and how fast it goes. An empty one stands at nothing."""
    fill = shown(save, made, card).fill
    return (fill.start_value, fill.rate) if fill else (0, 0)


def mix(save: Save, made: Catalogue, *cards: str) -> Save:
    return did(save, made, SaveMix(MIX, tuple(CardShare(CardId(c), 3333) for c in cards), "m"))


def left(town: Save, made: Catalogue) -> tuple[Save, int]:
    """The player's mix has had the job and no longer has, and where their round of it stands."""
    mixed = later(town, made, 500)
    assert bar(mixed, made)[0] > 0 < bar(mixed, made)[1]
    return mix(mixed, made, "cut_wood", "scavenge"), bar(mixed, made)[0]


@pytest.fixture(scope="module")
def idle(town: Save, made: Catalogue) -> Save:
    return left(town, made)[0]


def test_theirs_stands_the_same_after_one_step_and_after_thirty(idle: Save, made: Catalogue) -> None:
    assert bar(later(idle, made, 3000, 30), made) == bar(later(idle, made, 3000), made)
