"""A rule may name an everyday job whose store is full, with builds open that want what it makes (SC75, 863)."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import TapRule
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE as ONE
from ashfall_app.game.actions import SetRules
from ashfall_app.game.save import Save
from tests.economy.small import HOUR
from tests.game.taps.test_next_takes_all import HOLDS
from tests.game.taps.test_tap_a_build import MIX, did, hands, on
from tests.game.taps.test_tap_a_build import made as builds
from tests.game.taps.test_tap_a_build import town as built
from tests.story.conftest import made as whole

__all__ = ["builds", "built", "whole"]
LINES = {"scavenge": "stones", "cut_poles": "poles"}
FULL = 5000 * ONE


@pytest.fixture(scope="module")
def made(whole: Catalogue) -> Catalogue:
    names = [CardId(c) for c in ("field_track", "larder_floor", "wall_gap", "cut_wood", *LINES)]
    return replace(whole, cards={**whole.cards, **{c: replace(whole.cards[c], when=ALWAYS, needs={}, full_heat=False) for c in names}})


def filled(save: Save, made: Catalogue, line: str) -> Save:
    standing = made.cards[CardId(line)].standing
    assert standing is not None
    stores = [s for s, _ in standing.makes]
    assert StoreId(LINES[line]) in stores
    return replace(save, economy=replace(save.economy, stores={**save.economy.stores, StoreId("clay"): put(9 * ONE, save.economy.time),
                                                              **{s: put(FULL, save.economy.time) for s in stores}}))


@pytest.mark.parametrize("line", LINES)
def test_the_rule_is_passed_over_and_the_mix_goes_on(built: Save, made: Catalogue, line: str) -> None:
    ruled = did(filled(built, made, line), made, SetRules(PLAYER, (TapRule(HOLDS, CardId(line)),)))
    assert ruled.economy.days[PLAYER].rules and hands(ruled) is None and ruled.economy.days[PLAYER].active == MIX
    long, short = on(ruled, made, 3 * HOUR), ruled
    for _ in range(30):
        short = on(short, made, HOUR // 10)
    assert long.economy.stores == short.economy.stores and long.economy.cards == short.economy.cards
