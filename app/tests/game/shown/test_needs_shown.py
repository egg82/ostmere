"""A need of the opening on the page: the player sees the state it brings, and no store."""
from dataclasses import replace

from ashfall_app.design.opening.needs import Need
from ashfall_app.game.api import view
from tests.game.shown.test_view_small import WOOD, begun, book


def test_a_need_is_no_store_to_the_player() -> None:
    made = book()
    needing = replace(made, needs=(Need(WOOD),))
    assert WOOD in {s.store for s in view(begun(made), made).stores}
    assert WOOD not in {s.store for s in view(begun(needing), needing).stores}
