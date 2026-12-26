"""What `post_dry` reckons the town will have for the carts still to leave, and what a cart takes by its load (657)."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.effects import On
from ashfall_app.design.ids import EffectId
from ashfall_app.design.parts.worked_out import counted
from ashfall_app.economy.limits.later import LATER
from ashfall_app.economy.nights.post import post_dry
from ashfall_app.economy.owners import lacking, owing
from ashfall_app.economy.steps import town
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import units
from tests.economy.nights.test_post_fuel import HELD, NEWS, days, new, said, state
from tests.economy.small import rate, there
from tests.economy.towns import facts_of

HOME, PEAT_CART = EffectId("iii-5/r_cart_peat_home"), EffectId("iii-5/r_cart_peat")


@pytest.mark.parametrize(("way", "store", "has", "at_post", "an_hour", "dry"), [
    ("one", "charcoal", 100, 512, 0, True), ("one", "charcoal", 100, 512, 4, False),
    ("one", "charcoal", 200, 512, 0, False), ("one", "charcoal", 200, 512, -10, True),
    ("peat", "peat", 40, 580, 0, True), ("peat", "peat", 40, 580, 4, False),
    ("peat", "peat", 36, 512, 10, True)])  # The town's peat stops at its limit of 36, so no later cart is a whole load.
def test_what_the_town_makes_before_a_cart_leaves_is_counted(made: Catalogue, way: str, store: str, has: int, at_post: int,
                                                             an_hour: int, dry: bool) -> None:
    facts = {**NEWS, **state(fuel_way=way)}
    held = days(made, new(made, **{store: has}), HELD)[-1]
    held = replace(held, stores={**held.stores, StoreId("post_fuel"): put(units(at_post), held.time)})
    assert post_dry(town(held, made, facts_of(made, facts)), {StoreId(store): Fraction(an_hour)}) is dry


def test_no_state_that_the_game_counts_is_answered_by_the_sheets_rule(made: Catalogue) -> None:
    """The count wins. A rule left beside it answers in its place, and every settle takes the count for news."""
    assert not [str(s.id) for s in made.states.values() if counted(s) and str(s.id) in made.rules]


def test_the_rate_is_the_one_the_town_runs_at_now(made: Catalogue) -> None:
    more = rate("iii-5/made_charcoal", On.STORE, "charcoal", 3)
    two = replace(made, effects={**made.effects, more.id: more})
    held = days(made, new(made, charcoal=200), HELD)[-1]
    assert said(made, held, NEWS)[1] is False
    held = days(made, new(made, charcoal=100), HELD)[-1]
    assert (said(made, held, NEWS)[1], said(two, held, NEWS)[1]) == (True, False)


def test_a_load_is_told_by_the_field_and_not_by_the_rates_id(made: Catalogue) -> None:
    other = replace(made.effects[HOME], id=EffectId("iii-5/other_peat"))
    cart = made.effects[PEAT_CART]
    assert cart.load is not None
    rest = {name: e for name, e in made.effects.items() if name != HOME}
    two = replace(made, effects={**rest, other.id: other, cart.id: replace(cart, load=replace(cart.load, rate=other.id))})
    facts = {**NEWS, **state(fuel_way="peat")}
    held = days(two, new(two, peat=40), HELD)[-1]
    out = days(two, held, facts)[-1]
    assert there(out, "peat") == 0 and there(out, "post_fuel") == 512 - 160 + 24


IRON = EffectId("iii-1/r_peat_iron")


@pytest.mark.parametrize(("share", "peat", "brought"), [  # A whole load is the cart's own 58; a short one is the share of what there is.
    ("3/5", 0, 0), ("3/5", 40, 24), ("3/5", 500, 58), ("1/2", 40, 20)])
def test_a_short_peat_cart_counts_by_the_share_its_row_says(made: Catalogue, share: str, peat: int, brought: int) -> None:
    iron = replace(made.effects[IRON], amount=Fraction(share))
    so = replace(made, effects={**made.effects, IRON: iron})
    facts = {**NEWS, **state(fuel_way="peat")}
    held = days(so, new(so, peat=peat), HELD)[-1]
    out = days(so, held, facts)[-1]
    assert there(out, "post_fuel") == 512 - 160 + brought and IRON not in LATER
    assert lacking(made.effects[IRON], frozenset()) and (On.WORTH, "standing") not in owing(made)
