"""The fire's sound stops while the fire is out (design 678): the bed's `fire_of`, by the rule that a drawn fire has."""
from dataclasses import replace
from fractions import Fraction

from ashfall_app.economy.state import Day
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from tests.game.opening.drawn.test_still_drawn import put_so
from tests.game.opening.test_handover import before, made


def wood(save: Save, amount: int) -> Save:
    stores = {**save.economy.stores, StoreId("dry_wood"): put(int(Fraction(amount) * QUANTITY_SCALE), save.economy.time)}
    return replace(save, economy=replace(save.economy, stores=stores, pauses=()))


def heard(save: Save) -> bool:
    return "snd_fire" in [s.sound for s in view(save, made()).sounds]


def test_the_bed_stops_while_the_fire_is_out_and_plays_again_once_it_is_fed() -> None:
    lit = put_so(before("base"), stages={"ring_it": 1, "strike_fire": 1})
    idle = replace(lit, economy=replace(lit.economy, days={who: Day(None) for who in lit.economy.days}))
    assert [heard(wood(idle, n)) for n in (5, 0, 5)] == [True, False, True]
