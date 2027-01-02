"""What a floor with words for it says under its store, and that no time is told that the floor keeps from coming (ruling 1303)."""
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact
from ashfall_app.design.effects import On
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.known import Seam
from ashfall_app.game.screen import StoreView
from ashfall_app.game.show.desk import desk
from ashfall_app.game.show.head import stores
from tests.economy.small import rate
from tests.economy.towns import facts_of, holding
from tests.game.late_save import Ids, late_save
from tests.story.conftest import made

__all__ = ["made"]
FAT = StoreId("fat")


def fat(made: Catalogue, held: int, kept: bool, *rates: tuple[str, int]) -> StoreView:
    """The fat's row with `held` of it, moved by `rates`, before or after the floor holds."""
    town = replace(made, effects={**made.effects, **{e.id: e for e in (rate(name, On.STORE, "fat", by) for name, by in rates)}})
    save = late_save(Ids.of(made))
    save = replace(save, economy=holding(save.economy.time, fat=held))
    save = replace(save, page=replace(save.page, looked=replace(save.page.looked, stores=save.page.looked.stores | {FAT})))
    d = desk(save, town, Seam())
    d.work.facts = facts_of(town, {(Fact.OPENED, "iv-1"): True, (Fact.SEEN, "board_up"): kept})
    return next(s for s in stores(d) if s.store == FAT)


def test_it_says_what_is_kept_and_tells_no_time_when_the_store_is_empty(made: Catalogue) -> None:
    before = fat(made, 20, False, ("burns", -2))
    assert before.kept is None and before.empties_at is not None
    row = fat(made, 20, True, ("burns", -2))
    assert row.kept == "12 kept for whoever goes out" and row.empties_at is None
    assert row.now is not None and row.now.limit == units(12), "the page counts down no further"


def test_under_the_floor_no_time_outlasts_what_stopped_there(made: Catalogue) -> None:
    """What stopped draws again from the floor up, so the rate under it says nothing of when the store is full."""
    assert fat(made, 5, True, ("comes", 1)).fills_at is not None
    assert fat(made, 5, True, ("comes", 1), ("burns", -2)).fills_at is None
