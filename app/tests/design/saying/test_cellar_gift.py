"""478 and 493 on the real catalogue: what o_sun's card says the cellar has room for is what its gift brings, and raw meat and strips
share the cellar."""
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.changes import move
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.stores import amount_in
from ashfall_app.engine.core.ids import OfferId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from tests.design.saying.test_counted_names import asked, cellared, stocked

OWN = 36
"""What a store holds before a rate says otherwise (format.md, "Rates")."""


def brought(made: Catalogue, save: Save, store: str) -> Fraction:
    """By the gift of the answer that says so, as the visit moves it."""
    town = Loop(save.economy, made, facts_of(save, made, Seam())).now().town
    answer = next(a for a in made.questions[OfferId("o_sun")].answers if a.gives)
    gift = next(m for m in answer.gives if m.store == store and town.facts.holds(m.when))
    after, _ = move(town, gift)
    return Fraction(amount_in(after, StoreId(store)) - amount_in(save.economy, StoreId(store)), QUANTITY_SCALE)


@pytest.mark.parametrize(("meat", "strips"), [(0, 0), (10, 0), (36, 36), (60, 36), (36, 60), (50, 50), (84, 10), (84, 36)])
def test_r478_the_gift_of_strips_is_the_number_on_its_card(made: Catalogue, meat: int, strips: int) -> None:
    save = stocked(cellared(made, "cold"), meat=meat, smoked_strips=strips)
    said = asked(made, save, "cellar_room_strips")
    room = OWN + 48 - max(0, meat - OWN) - strips
    assert said == min(48, room) == brought(made, save, "smoked_strips")


@pytest.mark.parametrize(("roots", "meals"), [(0, 48), (40, 46), (131, 0)])
def test_r493_the_roots_number_stops_at_the_cellars_own(made: Catalogue, roots: int, meals: int) -> None:
    assert asked(made, stocked(cellared(made, "roots"), roots=roots), "cellar_room_roots") == meals
