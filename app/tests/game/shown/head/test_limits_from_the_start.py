"""A store has its limit from the moment it is on screen, though nothing was ever in it (SC46, SC75)."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.effects import On, StoreTarget
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from ashfall_app.game.screen import StoreView
from tests.game.opening.drawn.test_still_drawn import put_so
from tests.game.opening.test_handover import before, made


@pytest.fixture(scope="module")
def sheets() -> Catalogue:
    return made()


def never_held(save: Save, *stores: StoreId) -> Save:
    return replace(save, economy=replace(save.economy, stores={s: seg for s, seg in save.economy.stores.items() if s not in stores}))


def shown(save: Save, sheets: Catalogue) -> dict[StoreId, StoreView]:
    return {s.store: s for s in view(save, sheets).stores}


def test_smoked_has_its_limit_with_the_rack_up_and_nothing_smoked(sheets: Catalogue) -> None:
    save = never_held(put_so(before("base"), "t_first_wood", stages={"build_smoke_rack": 1}), StoreId("smoked"))
    there = shown(save, sheets)[StoreId("smoked")]
    assert there.now == Segment(save.economy.time, 0, 0, None) and there.cap is not None and there.cap >= 4 * QUANTITY_SCALE


def test_every_store_of_the_opening_has_its_limit_and_holds_nothing_from_the_start(sheets: Catalogue) -> None:
    limits = {t.store for e in sheets.effects.values() if e.on is On.CAP and e.id.startswith("i-0/") for t in e.reaches if isinstance(t, StoreTarget)}
    opens = replace(sheets, opens=replace(sheets.opens, stores={s: ALWAYS for s in sheets.opens.stores}))
    seen = shown(never_held(before("base"), *sheets.opens.stores), opens)
    assert set(seen) == set(sheets.opens.stores) and len(limits & set(seen)) > 5
    assert all(s.now is not None and s.now.start_value == 0 for s in seen.values())
    assert {name for name, s in seen.items() if s.cap is None} == set(seen) - limits
