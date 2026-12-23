"""The needs end with the opening (ruling 453): over the hand-over they slow nobody's hands, and the page tells of none."""
import pytest

from ashfall_app.design.conditions import Atom, Fact
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.hands.people import fit
from ashfall_app.game.api import advance, view
from ashfall_app.game.calendar import DAY
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from tests.game.opening.test_handover import PLAYS, made, pair


def pace(save: Save) -> object:
    return fit(Seam().town(save.economy, made(), facts_of(save, made(), Seam())), PLAYER)


def tired(save: Save) -> bool:
    return facts_of(save, made(), Seam()).holds(Atom(Fact.STATE, "tired"))


@pytest.mark.parametrize("play", PLAYS)
def test_no_need_acts_or_is_told_from_the_hand_over_on(play: str) -> None:
    was, now = pair(play)
    later = advance(now, made(), now.economy.time + DAY).save
    assert [(pace(save), view(save, made()).felt) for save in (now, later)] == [(1, ()), (1, ())]
    assert (pace(was) == 1) is not tired(was)


def test_some_play_ends_tired() -> None:
    assert {tired(pair(play)[0]) for play in PLAYS} == {True, False}
