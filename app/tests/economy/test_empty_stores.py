"""EN56, EN57 and EN124: what an empty store does to those who draw on it."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Name, Op, Value
from ashfall_app.design.effects import On
from ashfall_app.design.ids import ConsumerId, EffectId, StateId
from ashfall_app.design.records import StateDef, StateKind
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.state import Economy
from ashfall_app.economy.stores import Backing, Town
from ashfall_app.engine.core.ids import StoreId
from tests.economy.small import HOUR, OPEN, Number, begun, counted, line, rate, small, there, through, went
from tests.economy.test_split_spans import FACTS
from tests.economy.towns import holding

RACK, GAP, HEARTH, CAMP = FIRES = "i-2/r_rack_smoke", "i-1/r_watch_fire", "i-1/r_hearth", "i-1/r_camp_fire"
COOKED: dict[Name, Value] = {**OPEN, (Fact.STAGE, "cook_pot"): 1}


def drawn(loop: Loop, store: str) -> dict[str, Fraction]:
    return {str(x.source): -x.gets for x in loop.now().table.lines if x.store == store and x.want < 0}


def test_the_pot_empties_and_nobody_dies_of_it() -> None:
    made = small(cards=(line("cook_pot", {"meals": 6}, {"roots": 2}),), counts=("no_meal",), mouths=8)
    loop = begun(holding(meals=2, roots=0), made, COOKED, {"cook_pot": 1})
    assert counted(loop, "no_meal") is False
    went(loop, 1)
    assert there(loop.economy, "meals") == 0 and counted(loop, "no_meal") is True
    went(loop, 24 * 7)
    assert there(loop.economy, "meals") == 0 and counted(loop, "no_meal") is True
    assert not loop.economy.hurts and not loop.economy.cases


def test_an_empty_pot_opens_again_at_an_hour_of_what_is_eaten() -> None:
    made = small(rate("digging", On.STORE, "meals", 3), counts=("no_meal",), mouths=8)
    loop = went(begun(holding(meals=0), made, COOKED), Fraction(199, 100))
    assert counted(loop, "no_meal") is True
    assert counted(went(loop, Fraction(1, 100)), "no_meal") is False


def test_a_small_gift_to_an_empty_store_is_used() -> None:
    """Half an hour's worth, with nothing else coming in."""
    made = small(counts=("no_meal",), mouths=8)
    loop = begun(holding(meals=0), made, COOKED)
    loop.now()
    gift = holding(meals=1).stores
    loop = begun(replace(loop.economy, stores=gift), made, COOKED)
    assert counted(loop, "no_meal") is True
    assert there(went(loop, Fraction(1, 2)).economy, "meals") == 0


def ids(*names: str) -> tuple[EffectId, ...]:
    return tuple(EffectId(n) for n in names)


def fires(comes_in: Number, facts: Mapping[Name, Value] = OPEN) -> set[str]:
    """Those that burn on what comes in, each wanting one an hour."""
    burn = [rate(name, On.NEED, "dry_wood", 1) for name in FIRES]
    made = small(*burn, rate("cut", On.STORE, "dry_wood", comes_in))
    kept = Atom(Fact.STATE, "edward_work", Op.IS, "fire")
    order = (Case(kept, ids(RACK, GAP, CAMP, HEARTH)), Case(ALWAYS, ids(RACK, GAP, HEARTH, CAMP)))
    out = StateDef(StateId("wood_out"), StateKind.FLAG, (), None, None, measured=True, goes_out=order)
    made = replace(made, states={out.id: out})
    return {name for name, n in drawn(begun(holding(dry_wood=0), made, facts), "dry_wood").items() if n == 1}


def test_fires_go_out_in_the_order_the_sheet_says() -> None:
    assert [fires(n) for n in range(5)] == [set(), {CAMP}, {CAMP, HEARTH}, {CAMP, HEARTH, GAP}, {*FIRES}]


def test_the_hearth_goes_out_last_while_it_is_kept() -> None:
    assert fires(1, {**OPEN, (Fact.STATE, "edward_work"): "fire"}) == {HEARTH}


def test_the_real_fires_go_out_in_that_order(made: Catalogue) -> None:
    loop = begun(holding(dry_wood=0), made, FACTS)
    want = {str(x.source): -x.want for x in loop.now().table.lines if x.store == "dry_wood" and x.want < 0}
    assert want.keys() == {CAMP, HEARTH, RACK} and counted(loop, "wood_out") is True
    dries = begun(holding(dry_wood=0), made, FACTS, {"cut_wood": Fraction(1, 8)})
    comes_in = sum(x.gets for x in dries.now().table.lines if x.store == "dry_wood" and x.gets > 0)
    assert 0 < comes_in < want[CAMP] + want[HEARTH]
    first = min(comes_in, want[CAMP])
    assert drawn(dries, "dry_wood") == {CAMP: first, HEARTH: comes_in - first, RACK: 0}


def given(economy: Economy, store: str, to: str, part: int) -> Economy:
    return replace(economy, orders=replace(economy.orders, splits={StoreId(store): {ConsumerId(to): part}}))


def test_three_uses_share_equally_until_the_player_changes_one() -> None:
    uses = [rate(name, On.NEED, "fat", 2) for name in ("pot", "lamps", "salve")]
    made = small(*uses, rate("rendered", On.STORE, "fat", 3))
    assert drawn(begun(holding(fat=0), made), "fat") == {"pot": 1, "lamps": 1, "salve": 1}
    assert drawn(begun(given(holding(fat=0), "fat", "lamps", 5000), made), "fat") == {
        "pot": Fraction(3, 4), "lamps": Fraction(3, 2), "salve": Fraction(3, 4)}


def test_the_real_uses_of_fat_share_it(made: Catalogue) -> None:
    facts: dict[Name, Value] = {(Fact.OPENED, "iii-1"): True, (Fact.SEEN, "first_shift"): True, (Fact.DONE, "first_face"): True,
                                (Fact.STATE, "o_kitchen"): "stewpot"}
    pot, salve, lamps = "iii-1/r_fat_pot_wants", "iii-1/r_fat_salve_wants", "iii-1/r_fat_galleries"
    half, less = Fraction(1, 2), Fraction(3, 10)
    assert drawn(begun(holding(fat=0), made, facts), "fat") == {pot: half, salve: half, lamps: half}
    assert drawn(begun(given(holding(fat=0), "fat", lamps, 6000), made, facts), "fat") == {pot: less, salve: less, lamps: Fraction(9, 10)}


def reserve(_: Town) -> tuple[Backing, ...]:
    return (Backing(EffectId("made_up"), StoreId("meals"), StoreId("reserve"), Fraction(40)),)


def a_week_away(made: Catalogue, facts: Mapping[Name, Value]) -> None:
    """On an empty store, with 60 in the reserve above its floor, which last for some of the week."""
    loop = begun(holding(meals=0, reserve=100), made, facts, backings=reserve)
    eaten = -loop.now().table.rates[StoreId("reserve")]
    lasts = int(60 / eaten * HOUR)
    assert 0 < lasts < 168 * HOUR
    assert counted(through(loop, lasts - 60), "no_meal") is False
    assert 40 < there(loop.economy, "reserve") < 41 and there(loop.economy, "meals") == 0
    assert counted(through(loop, 168 * HOUR), "no_meal") is True
    assert there(loop.economy, "reserve") == 40


def test_the_pot_draws_on_the_reserve_down_to_its_floor() -> None:
    a_week_away(small(counts=("no_meal",), mouths=8), COOKED)


def test_the_real_pot_draws_on_a_reserve(made: Catalogue) -> None:
    a_week_away(made, FACTS)
