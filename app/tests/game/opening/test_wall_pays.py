"""A card that passes by itself gives by the camp's level that it took by: on main a bar moves both by each second's level, so what comes out
is always what went in (its engine/cards/lumps.py). With `camp_1` at 188, as recorded, the bar begun at 143 took 3 and gave 3."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.stores import amount_in, put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.actions import Send
from ashfall_app.game.api import Done, act, advance
from ashfall_app.game.save import Save
from tests.game.opening.player import begun, catalogue

WALL, DAMP, DRY, CAMP = CardId("lay_to_dry"), StoreId("damp_wood"), StoreId("dry_wood"), StoreId("camp")
BAR, FIRST_LEVEL = 45, 150


@pytest.fixture(scope="module")
def made() -> Catalogue:
    return catalogue()[0]


def with_camp(save: Save, items: int) -> Save:
    now = save.economy
    return replace(save, economy=replace(now, stores={**now.stores, CAMP: put(items * QUANTITY_SCALE, now.time)}))


def moved(made: Catalogue, camp: int, rises_after: int | None) -> tuple[int, int]:
    """What one bar takes and what it gives, with the camp so full as it begins, and at its first level so many seconds later."""
    save = begun(made).save
    now = save.economy
    stores = {**now.stores, DAMP: put(9 * QUANTITY_SCALE, now.time), DRY: put(0, now.time)}
    save = with_camp(replace(save, economy=replace(now, stores=stores), story=replace(save.story, seen={**save.story.seen, "t_first_wood": now.time})), camp)
    lit = act(save, made, now.time, Send(WALL, ()), save.actions)
    assert isinstance(lit, Done)
    save, took = lit.save, 9 * QUANTITY_SCALE - amount_in(lit.save.economy, DAMP)
    if rises_after is not None:
        save = with_camp(advance(save, made, now.time + rises_after).save, FIRST_LEVEL)
    came = advance(save, made, now.time + BAR)
    assert [(str(d.card), d.at - now.time) for d in came.finished if d.card == WALL] == [("lay_to_dry", BAR)]
    return took // QUANTITY_SCALE, amount_in(came.save.economy, DRY) // QUANTITY_SCALE


@pytest.mark.parametrize(("camp", "rises_after", "items"), [(0, None, 3), (0, 22, 3), (0, BAR - 1, 3), (FIRST_LEVEL, None, 5)])
def test_it_gives_as_many_as_it_took(made: Catalogue, camp: int, rises_after: int | None, items: int) -> None:
    assert moved(made, camp, rises_after) == (items, items)
