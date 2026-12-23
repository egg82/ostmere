"""What today's picture of the opening shows beside what is built, and when the town's picture has it."""
from dataclasses import replace

import pytest

from ashfall_app.economy.state import CardState
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.api import new_save
from ashfall_app.game.drawn import Light
from ashfall_app.game.joint import facts_of, settled
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.town import picture
from ashfall_app.design.ids import PlaceId
from tests.design.design_sheets import compiled
from tests.game.opening.test_handover import FIRST, before, over


def holding(save: Save, **stores: int) -> Save:
    """The save with this much in these stores, and what follows from it settled."""
    had = {StoreId(s): put(n * QUANTITY_SCALE, save.economy.time) for s, n in stores.items()}
    return settled(replace(save, economy=replace(save.economy, stores={**save.economy.stores, **had})), compiled(), Seam())


def states_of(save: Save) -> dict[str, str | None]:
    """Each piece of the town's picture, and the state it is in."""
    got = picture(compiled(), facts_of(save, compiled(), Seam()), PlaceId("town"), Light.DAY)
    assert got is not None
    return {p.piece: p.state for p in got.pieces}


HEAPS = {"stones": ("opened_stones", {1: "one", 3: "two", 6: "three"}),
         "damp_wood": ("opened_damp", {1: "one", 4: "two", 8: "three"}),
         "dry_wood": ("opened_dry", {1: "one", 4: "two"})}
"""By store: its heap, and the least held at which each size is shown."""


@pytest.mark.parametrize("store", HEAPS)
def test_a_heap_is_as_large_as_what_is_held(store: str) -> None:
    piece, sizes = HEAPS[store]
    start = new_save(compiled(), 1, FIRST)
    assert piece not in states_of(start)
    levels = sorted({n for size in sizes for n in (size, size - 1) if n})
    expected = [sizes[max(size for size in sizes if size <= n)] for n in levels]
    assert [states_of(holding(start, **{store: n}))[piece] for n in levels] == expected
    full = holding(start, **{store: max(sizes)})
    assert states_of(holding(full, **{store: 1}))[piece] == sizes[1]
    assert piece not in states_of(holding(full, **{store: 0}))


@pytest.mark.parametrize("store", HEAPS)
def test_a_heap_ends_with_the_opening(store: str) -> None:
    piece, sizes = HEAPS[store]
    was = holding(before("base"), **{store: max(sizes)})
    assert piece in states_of(was)
    assert piece not in states_of(over(was))


def at_card(save: Save, card: str, stage: int, working: bool = False) -> Save:
    """The save with this card so often done, and at work or not."""
    state = CardState(stage=stage, ends=save.economy.time + 1 if working else None)
    return settled(replace(save, economy=replace(save.economy, cards={**save.economy.cards, CardId(card): state})), compiled(), Seam())


def test_the_drying_rail_is_there_from_the_first_drying_and_holds_wood_while_it_runs() -> None:
    start = new_save(compiled(), 1, FIRST)
    saves = (start, at_card(start, "lay_to_dry", 0, working=True), at_card(start, "lay_to_dry", 1), at_card(start, "lay_to_dry", 1, working=True))
    assert [states_of(save).get("opened_drying") for save in saves] == [None, "drying", "bare", "drying"]
