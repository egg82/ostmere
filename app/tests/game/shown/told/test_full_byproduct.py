"""SC43: a card is said to waste only when no store it makes into has room, and never a rate that reads as nothing."""
from fractions import Fraction
from types import SimpleNamespace
from typing import cast

import pytest

from ashfall_app.design.ids import PersonId
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.game.show.desk import Desk
from ashfall_app.game.show.hands import _full  # pyright: ignore[reportPrivateUsage]
from tests.economy.small import begun, line, small, went
from tests.economy.towns import holding

FAT, MEALS = StoreId("fat"), StoreId("meals")


def told(full: set[StoreId], fat: Fraction) -> set[StoreId]:
    cook = line("cook", {"meals": 4, "fat": fat})
    made = small(cards=(cook,))
    loop = went(begun(holding(meals=36 if MEALS in full else 0, fat=36), made, hands={"cook": 1}), 1)
    at = SimpleNamespace(table=loop.now().table, full=frozenset(full))
    d = SimpleNamespace(at=at, cards=[cook], catalogue=SimpleNamespace(shown_stores=frozenset({FAT, MEALS})))
    return {store for card, store, _ in _full(cast(Desk, d), PersonId("on_cook")) if card == CardId("cook")}


def test_a_by_product_with_no_room_is_no_waste_while_the_main_store_has_room() -> None:
    assert told({FAT}, Fraction(1)) == set()


def test_with_every_store_full_each_is_said() -> None:
    assert told({FAT, MEALS}, Fraction(1)) == {FAT, MEALS}


@pytest.mark.parametrize(("fat", "said"), [(Fraction(1, 100), False), (Fraction(1, 10), True)])
def test_what_rounds_to_nothing_is_not_told(fat: Fraction, said: bool) -> None:
    assert (FAT in told({FAT, MEALS}, fat)) is said
