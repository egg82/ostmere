"""What a hurt on the real sheets `clears` is taken by the story once its days are over."""
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.plan import plan_of
from ashfall_app.economy.state import Hurt
from ashfall_app.game.api import advance, new_save
from tests.economy.small import HOUR
from tests.story.conftest import made

__all__ = ["made"]


def test_the_story_takes_what_each_hurt_clears(made: Catalogue) -> None:
    rates = [(rate.id, rate.clears) for rate in plan_of(made).catalogue.hurts if rate.clears]
    assert rates
    begun = new_save(made, 1, 20 * HOUR)
    story = replace(begun.story, states={**begun.story.states, **{state: True for _, state in rates}})
    for cause, state in rates:
        for left, kept in ((0, None), (30 * 24 * HOUR, True)):
            until = begun.economy.time + left
            hurt = Hurt(PLAYER, cause, begun.economy.time, until, until, up=True, clears=(state,))
            save = replace(begun, story=story, economy=replace(begun.economy, hurts=(hurt,)))
            got = advance(save, made, begun.economy.time + 60).save
            assert got.story.states.get(state) == kept, (cause, left)
