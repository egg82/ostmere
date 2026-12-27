"""The town's meals have the room any store opens with (OPENS_WITH), on the real sheets and through the game's own view."""
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import StretchId
from ashfall_app.economy.state import CardState
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.api import new_save, view
from tests.economy.small import HOUR
from tests.game.past_opening import past_opening
from tests.story.conftest import made

__all__ = ["made"]
MEALS = StoreId("meals")


def room(made: Catalogue, behind_the_door: bool) -> int | None:
    save = past_opening(new_save(made, 7, 20 * HOUR), made)
    story, cards = save.story, save.economy.cards
    if behind_the_door:   # relined, which `lift_room` reads from its build
        story = replace(story, opened=story.opened | {StretchId("ii-7")})
        cards = {**cards, CardId("reline"): CardState(stage=1)}
    stores = {**save.economy.stores, MEALS: put(units(10), save.economy.time)}
    got = view(replace(save, story=story, economy=replace(save.economy, cards=cards, stores=stores)), made)
    return next(row.cap for row in got.stores if row.store == MEALS)


def test_the_towns_meals_stop_at_thirty_six_until_something_makes_room(made: Catalogue) -> None:
    assert room(made, False) == units(36)
    assert room(made, True) == units(136)
