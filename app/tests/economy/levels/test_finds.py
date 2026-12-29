"""SC46: a store that comes by a find has no limit, no rule may name it, and the page is told which it is."""
from dataclasses import replace

from tests.game.shown.random_saves import random_save

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.limits.asked import rule_fits
from ashfall_app.economy.state import AmountMark, MixRule, OnStore
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import MixId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.api import view
from ashfall_app.game.known import Seam
from ashfall_app.game.show.desk import desk

BEAMS, STONES = StoreId("beams"), StoreId("stones")


def under(store: StoreId) -> MixRule:
    return MixRule(OnStore(store, False, AmountMark(units(10)), AmountMark(units(20))), MixId("town:1"))


def test_the_sheets_say_which_stores_are_found(made: Catalogue) -> None:
    assert made.finds == {"beams", "barley_seed", "dried_caps", "walked_meat", "wolf_pelts", "singed_coats", "flat_cakes", "wolf_hair", "mourner_hair",
                          "road_iron", "old_iron", "chewed_paper", "ward_stones", "oilcloth"}


def test_a_find_has_no_limit_no_rule_and_its_row_says_so(made: Catalogue) -> None:
    save = random_save(made, 4, False)
    economy = save.economy
    held = {**economy.stores, BEAMS: put(units(3), economy.time), STONES: put(units(3), economy.time)}
    save = replace(save, economy=replace(economy, stores=held))
    town = desk(save, made, Seam()).at.town
    assert made.finds <= town.plan.uncapped
    assert (rule_fits(town, under(STONES)), rule_fits(town, under(BEAMS))) == (True, False)
    rows = {row.store: (row.find, row.cap is None) for row in view(save, made).stores}
    assert (rows[BEAMS], rows[STONES]) == ((True, True), (False, False))
