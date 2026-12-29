"""`start` (format.md): a count has it from the first moment of the game, nothing sets it again, and a save that lacks it gets
it as it is loaded."""
from dataclasses import replace

from tests.economy.small import small, there
from tests.economy.towns import holding

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.parts.counted import Heap
from ashfall_app.economy.steps import begin
from ashfall_app.economy.stores import stocked
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.game.api import new_save, view
from ashfall_app.game.joint import settled
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save, decode, encode

MADE = replace(small(), heaps={StoreId("mound"): Heap(100, StoreId("thing"))})


def test_a_new_town_has_it() -> None:
    assert there(begin(MADE, 0), "mound") == 100


def test_one_that_lacks_it_gets_it_and_one_that_has_it_keeps_what_it_has() -> None:
    assert there(stocked(holding(thing=1), MADE), "mound") == 100
    for had in (0, 40):
        kept = holding(mound=had)
        assert stocked(kept, MADE) is kept


def lacking(save: Save, store: str) -> Save:
    stores = {s: seg for s, seg in save.economy.stores.items() if s != store}
    return replace(save, economy=replace(save.economy, stores=stores))


def test_the_real_town_has_the_heap_from_the_start_and_a_loaded_save_gets_it(made: Catalogue) -> None:
    new = new_save(made, 1, 40_000)
    old = decode(encode(lacking(new, "heap")))
    assert "heap" not in old.economy.stores
    assert [there(s.economy, "heap") for s in (new, settled(old, made, Seam()))] == [264, 264]


def test_the_opening_shows_nothing_of_it(made: Catalogue) -> None:
    new = new_save(made, 1, 40_000)
    assert view(new, made) == view(lacking(new, "heap"), made)
