"""A player who leaves the game with the shortest of the opening's lines in the mix."""
import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import CardShare
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.game.actions import Action, RunMix, SaveMix, SceneShown
from ashfall_app.game.api import Done, act, advance, new_save, visit
from ashfall_app.game.save import Save
from tests.economy.small import HOUR
from tests.story.conftest import made

__all__ = ["made"]

MIX = MixId("m")
WHILE = HOUR // 30


def did(save: Save, made: Catalogue, action: Action) -> Save:
    got = act(save, made, save.economy.time, action, save.actions)
    assert isinstance(got, Done), got
    return got.save


def started(made: Catalogue) -> Save:
    save = visit(new_save(made, 1, 20 * HOUR), made, 4 * HOUR, True).save
    while save.story.unshown:
        save = did(save, made, SceneShown(save.story.unshown[0].beat))
    return save


def steps(save: Save, made: Catalogue, shares: dict[str, int]) -> int:
    """How often time stops on the way through two minutes, each stop a settling of the whole town."""
    save = did(save, made, SaveMix(MIX, tuple(CardShare(CardId(k), n) for k, n in shares.items()), "m"))
    save, asked = did(save, made, RunMix(PLAYER, MIX)), 0

    def stop() -> bool:
        nonlocal asked
        asked += 1
        return False
    assert advance(save, made, save.economy.time + WHILE, stop).caught_up
    return asked


@pytest.mark.xfail(strict=True, reason="WR1-1: an hour away with `rest` in the mix takes seconds to catch up, a night takes minutes")
def test_time_with_rest_in_the_mix_takes_no_more_steps_than_without(made: Catalogue) -> None:
    save = started(made)
    without, beside = steps(save, made, {"forage": 5000}), steps(save, made, {"forage": 5000, "rest": 5000})
    assert beside <= 2 * without, (beside, without)
