"""One store of ward-stones (EN162): what goes into it, and the lamps bound from it when the lodge is picked."""
from collections.abc import Mapping
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Value
from ashfall_app.design.effects import StateTarget
from ashfall_app.design.ids import EffectId, StateId
from ashfall_app.economy.changes import pay
from ashfall_app.economy.fires import fired
from ashfall_app.economy.measures import ROWS
from ashfall_app.economy.settling.counts import count_of
from ashfall_app.economy.state import CardState, Economy
from ashfall_app.economy.stores import amount_in
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.story.marks import OF_STORES
from tests.economy.towns import holding

from tests.economy.nights.lamps.test_bound import LODGE, counted, taken, town


def after(made: Catalogue, economy: Economy, finished: Mapping[str, CardState] = {}, **states: Value) -> Economy:
    """One firing, with these cards as they are."""
    economy = replace(economy, cards={**economy.cards, **{CardId(c): s for c, s in finished.items()}})
    facts = LODGE | {(Fact.STATE, name): value for name, value in states.items()}
    return fired(town(made, economy, facts).now().town)


def held(economy: Economy) -> tuple[int, ...]:
    return tuple(amount_in(economy, StoreId(s)) // QUANTITY_SCALE for s in ("ward_stones", "lens", "silver"))


@pytest.mark.parametrize(("loads", "stores"), [(0, (0, 0, 0)), (6, (6, 0, 0)), (7, (6, 1, 0)), (12, (6, 6, 0)), (13, (6, 6, 1)),
                                               (24, (6, 6, 12))])
def test_each_load_goes_into_its_store_once(made: Catalogue, loads: int, stores: tuple[int, int, int]) -> None:
    once = after(made, holding(), o_cold="beacon", deep_loads=loads)
    assert held(once) == stores
    assert held(after(made, once, o_cold="beacon", deep_loads=loads)) == stores


@pytest.mark.parametrize("loads", [0, 7, 13])
def test_the_crew_that_strips_the_stacks_brings_the_rest(made: Catalogue, loads: int) -> None:
    economy = after(made, holding(), o_cold="beacon", deep_loads=loads)
    loop = town(made, economy, LODGE)
    for n in range(3):
        economy, _ = pay(replace(loop.now().town, economy=economy), made.effects[EffectId(f"iv-6/deep_strip/pays/{n}")])
    economy = after(made, economy, {"deep_strip": CardState(stage=1)}, o_cold="beacon", deep_loads=24)
    assert held(economy) == (6, 6, 12)


@pytest.mark.parametrize("card", ["lift_long", "lift_short", "lens_lift", "row_lift", "cairn_unpick"])
def test_a_lifted_stone_goes_into_the_store(made: Catalogue, card: str) -> None:
    lifted = after(made, holding(), {card: CardState(stage=6, owed=True)}, o_cold="beacon")
    assert held(lifted)[0] == 1
    assert "ward_stones" in OF_STORES, "the story's mark keeps no second count of it"
    assert ROWS[StateId("ward_stones")].value  # read off the store


@pytest.mark.parametrize(("stones", "silver", "lamps", "bound"), [(10, 0, (4,), 4), (1, 6, (4,), 2), (0, 0, (4,), 0),
                                                                   (3, 0, (0,), None), (21, 0, (4, 2), 6)])
def test_picking_the_lodge_binds_the_lamps_that_stand_once(made: Catalogue, stones: int, silver: int, lamps: tuple[int, ...],
                                                          bound: int | None) -> None:
    road = {f"lamps_{n + 1}": count for n, count in enumerate(lamps)}
    picked = after(made, holding(silver=silver, ward_stones=stones), {}, **road)
    assert counted(picked) == ((None, None) if bound is None else (bound, sum(lamps) - bound))
    again = after(made, picked, {}, **road)
    assert counted(again) == counted(picked) and held(again) == held(picked)
    shares = [c.whole for c in again.claims if c.source == "iv-7/r_lodge_share"]
    each = made.effects[EffectId("iv-7/r_lodge_share")]
    assert len(shares) == bool(bound) and (not bound or shares[0] > 0 and each.amount)


def test_the_share_is_owed_for_each_lamp_bound(made: Catalogue) -> None:
    one, four = (after(made, holding(ward_stones=10), lamps_1=n).claims for n in (1, 4))
    assert [c.whole for c in four] == [4 * c.whole for c in one]


def test_a_later_mix_leaves_the_plain_lamps_and_their_cost(made: Catalogue) -> None:
    economy = after(made, holding(ward_stones=1), lamps_1=4)
    assert taken(made, "iv-7/r_lodge_plain_share", economy, lodge_mix="dim") == 6


@pytest.mark.parametrize(("out", "plain", "bound"), [(0, 2, 2), (2, 0, 2), (3, 0, 1), (12, 0, 0)])
def test_the_lamps_that_are_out_take_nothing(made: Catalogue, out: int, plain: int, bound: int) -> None:
    economy = after(made, holding(ward_stones=3), lamps_1=4)
    assert counted(economy) == (2, 2)
    at = town(made, economy, LODGE | {(Fact.STATE, "lamps_1"): 4, (Fact.STATE, "lamps_gone"): out}).now().town
    assert count_of(StateTarget(StateId("lamps_plain")), at.economy, at.facts, ()) == plain
    assert count_of(StateTarget(StateId("lamps_bound")), at.economy, at.facts, ()) == bound
    assert counted(at.economy) == (2, 2)
