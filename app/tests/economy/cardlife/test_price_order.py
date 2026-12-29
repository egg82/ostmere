from ashfall_app.economy.food import fed
from ashfall_app.economy.state import Trip
from ashfall_app.engine.core.ids import StoreId
from tests.economy.small import begun, card, small
from tests.economy.towns import holding


def test_a_price_keeps_the_order_the_sheets_give_it() -> None:
    """The page lists it so, and the first store that is short is the one the card speaks of. Eight stores: a set would have to
    fall into this order by chance for every hash seed, one in 40,320."""
    job = card("job")
    town = begun(holding(), small(cards=(job,))).now().town
    price = {StoreId(s): n for n, s in enumerate(("wood", "stone", "iron", "cloth", "salt", "rope", "oil", "clay"), 1)}
    assert list(fed(town, job, Trip((), (), 0, 0, {}), price)) == list(price)
