"""What every other tile says while a round has the player's hands (SC23)."""
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.api.game.work import Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.economy.state import CardState
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE as ONE
from ashfall_app.game.actions import Refusal, Send
from ashfall_app.game.api import act, new_save, view
from tests.economy.small import HOUR
from tests.game.past_opening import past_opening
from tests.story.conftest import made as whole

__all__ = ["whole"]
ROAST, FIRE = CardId("cook_roots"), CardId("strike_fire")


@pytest.fixture(scope="module")
def busy(whole: Catalogue) -> dict[str, Card]:
    """The first roast of a town whose fire was never struck by its card, so that the job in hand has a need of its own with words.
    It brings a meal, or past the opening it wouldn't run (test_nobody_hungry.py)."""
    made = replace(whole, cards={**whole.cards, ROAST: replace(whole.cards[ROAST], when=ALWAYS, brings={StoreId("meals"): ONE})})
    save = past_opening(new_save(made, 1, 6 * HOUR), made)
    economy = replace(save.economy, stores={**save.economy.stores, StoreId("roots"): put(20 * ONE, save.economy.time)},
                      cards={**save.economy.cards, ROAST: CardState(), FIRE: CardState()})
    got = act(replace(save, economy=economy), made, save.economy.time, Send(ROAST, ()), save.actions)
    assert not isinstance(got, Refusal), got
    now = view(got.save, made)
    assert now.days[0].job == ROAST and now.halves[ROAST]
    return {c.card: c for c in wire_view(now).cards}


def test_no_tile_has_the_need_of_the_job_in_hand(busy: dict[str, Card]) -> None:
    waiting = {c: card.blocked for c, card in busy.items() if card.may_queue and card.blocked and not card.blocked.short}
    assert len(waiting) > 3
    assert {c: b.unmet for c, b in waiting.items() if b.unmet or b.halves} == {}
