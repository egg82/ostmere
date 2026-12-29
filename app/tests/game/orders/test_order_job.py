"""1128: an order that is taken back gives all that was set aside for it back to the stores."""
from dataclasses import replace

from ashfall_app.economy.orders import TakenBack, ordered
from ashfall_app.economy.state import CardState
from ashfall_app.economy.stores import amount_in
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from tests.game.opening.player import catalogue
from tests.game.shown.hands.test_others_jobs import kept, town_of


def test_what_was_set_aside_for_an_order_goes_back_into_the_stores_whole() -> None:
    job, laid = CardId("smoke_walked"), {StoreId("dry_wood"): 7 * QUANTITY_SCALE, StoreId("stones"): 1}
    town = town_of(kept()[-1], catalogue(True)[0])
    town = replace(town, economy=replace(town.economy, cards={**town.economy.cards, job: CardState(tapped=True, pile=laid)}))
    back = ordered(town, TakenBack(job))
    assert back.cards[job] == CardState()
    assert {store: amount_in(back, store) - amount_in(town.economy, store) for store in laid} == laid
