"""A job in town that only one person can do brings them in from the post (SC88), over the real sheets."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.engine.core.ids import CardId
from tests.economy.small import DAY
from tests.game.joined import start
from tests.game.runs.test_run_again import looked_in, on
from tests.story import small as story
from tests.story.conftest import made

__all__ = ["made"]


@pytest.mark.parametrize(("lives", "done"), [("town", 1), ("post", 1), ("road", 0)])
def test_the_only_one_who_can_comes_in_from_the_post_and_from_nowhere_else(made: Catalogue, lives: str, done: int) -> None:
    save = story.with_states(start(made, meals=500, dry_wood=900), ashcap_way="test", lettice_is=lives)
    save = looked_in(replace(save, story=replace(save.story, opened=save.story.opened | {"ii-3", "ii-5"})), made)
    state = on(save, made, 2 * DAY).economy.cards.get(CardId("test_caps"))
    assert (state.stage if state else 0) == done
