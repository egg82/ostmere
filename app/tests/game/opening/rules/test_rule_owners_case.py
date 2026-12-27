"""The case that a rule's second condition was asked for (SC75), on the opening's kept saves with their own limits, without the larder:
tap `smoke_catch` at or over 50% of the catch and under 10% of the smoked. Its limit is 4, so under 10% is 0.4 of a piece or less, and the
condition lets go no nearer than 1.4, a whole piece past."""
from dataclasses import replace

import pytest

from ashfall_app.economy.stores import amount_in, put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.api import visit
from ashfall_app.game.save import Save
from tests.game.opening.cut_in.test_ready_starts import kept
from tests.game.opening.player import catalogue

CATCH, SMOKED, SMOKE = StoreId("catch"), StoreId("smoked"), CardId("smoke_catch")


@pytest.fixture(scope="module", autouse=True)
def sheets() -> None:
    """Timed apart from the checks: the first to ask compiles them."""
    catalogue()


def opening(at: int, **amounts: int) -> Save:
    """The kept save of that second without the larder, with those amounts in its stores."""
    save, made = kept(at), catalogue()[0]
    economy, now = save.economy, save.economy.time
    stores = {**economy.stores, **{StoreId(s): put(units(n), now) for s, n in amounts.items()}}
    stores[SMOKED] = put(min(amount_in(economy, SMOKED), units(4)) if "smoked" not in amounts else units(amounts["smoked"]), now)
    cards = {c: s for c, s in economy.cards.items() if c != "build_larder"}
    return visit(replace(save, economy=replace(economy, stores=stores, cards=cards)), made, now, True).save
