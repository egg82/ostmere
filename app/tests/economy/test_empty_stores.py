"""EN56, EN57 and EN124: what an empty store does to those who draw on it."""
from collections.abc import Mapping
from dataclasses import fields, replace
from fractions import Fraction
from itertools import pairwise
from typing import get_args

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Name, Op, Value
from ashfall_app.design.effects import Effect, On
from ashfall_app.design.ids import ConsumerId, EffectId, StateId
from ashfall_app.design.records import StateDef, StateKind
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.settling.instant import Instant
from ashfall_app.economy.state import Economy, Orders
from ashfall_app.economy.stores import Backing, Town, put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.economy.loads.lying import count_of
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.actions import Action, OrderList
from ashfall_app.game.town.now import now_of
from ashfall_app.story.steps import begin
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
    assert loop.economy.pauses
    assert not went(loop, Fraction(1, 100)).economy.pauses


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
    assert set(now_of(made, begin(made), loop.now()).out) == want.keys()
    empty = holding(dry_wood=0)
    lying = {count_of(made.cards[CardId("drying_wall")]): put(3 * QUANTITY_SCALE, empty.time)}   # a load on the wall
    wall = made.cards[CardId("drying_wall")]
    assert wall.standing
    slow = replace(wall, standing=replace(wall.standing, by_itself=Fraction(1)))   # less than the two fires want
    dries = begun(replace(empty, stores={**empty.stores, **lying}), replace(made, cards={**made.cards, slow.id: slow}), FACTS, {"cut_wood": Fraction(1, 8)})
    comes_in = sum(x.gets for x in dries.now().table.lines if x.store == "dry_wood" and x.gets > 0)
    assert 0 < comes_in < want[CAMP] + want[HEARTH]
    first = min(comes_in, want[CAMP])
    assert drawn(dries, "dry_wood") == {CAMP: first, HEARTH: comes_in - first, RACK: 0}


DUSK = 20 * HOUR
LIT: dict[Name, Value] = {**FACTS, (Fact.DONE, "watch_fire"): True}


def by_night(made: Catalogue, comes_in: Number, *others: Effect) -> Loop:
    """The real sheets after dark with no dry wood, where all four fires want some."""
    more = (rate("i-1/comes", On.STORE, "dry_wood", comes_in), *others)
    return begun(replace(holding(dry_wood=0), time=DUSK), replace(made, effects={**made.effects, **{e.id: e for e in more}}), LIT)


def test_what_the_fires_get_between_them_feeds_the_last_to_stop_first(made: Catalogue) -> None:
    """Ruling 529, design's cases."""
    assert {str(x.source): -x.want for x in by_night(made, 3).now().table.lines if x.store == "dry_wood" and x.want < 0} == {CAMP: 1, HEARTH: 2, GAP: 1, RACK: 1}
    assert drawn(by_night(made, 3), "dry_wood") == {CAMP: 1, HEARTH: 2, GAP: 0, RACK: 0}
    assert drawn(by_night(made, Fraction(7, 2)), "dry_wood") == {CAMP: 1, HEARTH: 2, GAP: Fraction(1, 2), RACK: 0}


def test_the_fire_at_the_gap_burns_only_after_dark(made: Catalogue) -> None:
    assert GAP not in drawn(begun(holding(dry_wood=0), made, LIT), "dry_wood") and GAP in drawn(by_night(made, 0), "dry_wood")


def test_what_is_not_on_the_list_keeps_its_equal_part(made: Catalogue) -> None:
    """Five draw on 3 an hour: 3/5 each. The four fires' 12/5 goes down the list."""
    drying = rate("i-1/drying", On.NEED, "dry_wood", 1)
    assert drawn(by_night(made, 3, drying), "dry_wood") == {"i-1/drying": Fraction(3, 5), CAMP: 1, HEARTH: Fraction(7, 5), GAP: 0, RACK: 0}


def test_the_wood_is_out_only_while_a_fire_that_wants_some_gets_none(made: Catalogue) -> None:
    assert [counted(by_night(made, n), "wood_out") for n in (0, 3, Fraction(7, 2), Fraction(9, 2), 5)] == [True, True, True, False, False]
    assert there(by_night(made, Fraction(9, 2)).economy, "dry_wood") == 0


def given(economy: Economy, store: str, to: str, part: int) -> Economy:
    return replace(economy, orders=replace(economy.orders, splits={StoreId(store): {ConsumerId(to): part}}))


def test_three_uses_share_equally_until_the_player_changes_one() -> None:
    uses = [rate(name, On.NEED, "fat", 2) for name in ("pot", "lamps", "salve")]
    made = small(*uses, rate("rendered", On.STORE, "fat", 3))
    assert drawn(begun(holding(fat=0), made), "fat") == {"pot": 1, "lamps": 1, "salve": 1}
    assert drawn(begun(given(holding(fat=0), "fat", "lamps", 5000), made), "fat") == {
        "pot": Fraction(3, 4), "lamps": Fraction(3, 2), "salve": Fraction(3, 4)}


COOKING: dict[Name, Value] = {(Fact.OPENED, "i-1"): True, (Fact.OPENED, "i-7"): True, (Fact.DONE, "hang_pot"): True}


def test_the_real_uses_of_fat_go_out_in_the_order_the_sheet_says(made: Catalogue) -> None:
    """The lamps below want 1 an hour, the pot 1 and salve a half; the last to go out is fed first. The fat is what the cooking makes."""
    facts: dict[Name, Value] = {(Fact.OPENED, "iii-1"): True, (Fact.SEEN, "first_shift"): True, (Fact.DONE, "first_face"): True,
                                (Fact.STATE, "o_kitchen"): "stewpot", **COOKING}
    pot, salve, lamps = "iii-1/r_fat_pot_wants", "iii-1/r_fat_salve_wants", "iii-1/r_fat_galleries"
    short = begun(holding(fat=0, meals=0, roots=100, meat=100, dry_wood=100), made, facts, {"pot_stew": "3/2"})
    assert drawn(short, "fat") == {lamps: 1, pot: Fraction(1, 2), salve: 0}
    assert (counted(short, "fat_out"), counted(short, "no_fat")) == (True, True)
    assert set(now_of(made, begin(made), short.now()).out) == {salve}
    enough = begun(holding(fat=0, meals=0, roots=100, meat=100, dry_wood=100), made, {**facts, (Fact.STATE, "o_kitchen"): "renderer"}, {"pot_fat": 1})
    assert drawn(enough, "fat") == {lamps: 1, pot: 1, salve: Fraction(1, 2)} and counted(enough, "fat_out") is False


def test_screen_1902_keeps_its_stand_in_until_a_store_s_order_can_be_moved() -> None:
    """Ruling 920. Red with SC82's handle built: give screen.1902 the sheet's own text back (8a1cfd251) and drop this test."""
    assert [which.value for which in OrderList] == ["chain", "carts", "bill", "parties"]
    assert [one.__name__ for one in get_args(Action.__value__) if "store" in {f.name for f in fields(one)}] == ["SplitStore"]
    assert [f.name for f in fields(Orders)] == ["chain", "chain_in_force", "carts", "bill", "parties", "splits", "placed",
                                               "feeds_asked", "feeds_paid", "queue"]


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


COVERS: dict[Name, Value] = {(Fact.OPENED, "i-5"): True, (Fact.STATE, "frost_way"): "covers", (Fact.STATE, "season"): "clear",
                             (Fact.SEEN, "T4"): True}
LAMP: dict[Name, Value] = {(Fact.OPENED, "i-5"): True, (Fact.STATE, "door_lamp"): "lit", (Fact.SEEN, "B14"): True}


@pytest.mark.parametrize(("drawer", "store", "state", "facts", "held"), [
    ("i-5/r_covers", "pelts", "no_pelts", COVERS, 1), ("i-5/r_lamp_fat", "fat", "no_fat", LAMP, 0)])
def test_a_rate_that_an_empty_store_stops_is_back_at_an_hour_of_it(
        made: Catalogue, drawer: str, store: str, state: str, facts: Mapping[Name, Value], held: int) -> None:
    """Less comes in than it takes. It would else stop and start at the empty mark every few seconds."""
    comes = rate("i-5/comes", On.STORE, store, Fraction(1, 20))
    made = replace(made, effects={**made.effects, comes.id: comes})
    loop = begun(replace(holding(**{store: held}), time=DUSK), made, facts)
    drawing: list[bool] = []

    def see(at: Instant) -> None:
        drawing.append(drawer in {str(x.source) for x in at.table.lines})
        assert len(drawing) < 100, "stops and starts"

    for look in range(1, 19):
        assert loop.run(DUSK + look * HOUR // 6, seen=see) is None
    assert True in drawing and sum(a != b for a, b in pairwise(drawing)) < 8, "stops and starts"
    assert counted(loop, state) is not (drawer in drawn(loop, store))
