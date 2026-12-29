"""EN57 and EN125: what a night takes, evenly from 17:00 to 05:00, and what it brings at its dawn."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Fact, Name, Op, Value
from ashfall_app.design.effects import On, Per
from ashfall_app.design.ids import EffectId
from ashfall_app.design.records import Move
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.nights.sheets import R_LIT_SHEETS
from ashfall_app.economy.steps import apply, dawn, run
from ashfall_app.engine.core.ids import StoreId
from tests.economy.small import DAY, HOUR, OPEN, Played, begun, counted, rate, small, there, through, went
from tests.economy.towns import facts_of, holding

type Oils = tuple[Fraction, Fraction]


def a_day(made: Catalogue, facts: Mapping[Name, Value], **stores: int) -> dict[str, Fraction]:
    """What is in each store after a day and the dawn that ends it."""
    economy = holding(**stores)
    while economy.time < DAY:
        economy = run(economy, made, facts_of(made, facts), DAY, 1).economy
    economy = dawn(economy, made, facts_of(made, facts), frozenset(), 1).economy
    return {store: there(economy, store) for store in economy.stores}


def test_fat_goes_on_filling_as_the_tallow_starts() -> None:
    turned = Atom(Fact.SEEN, "fog_turn")
    made = small(rate("kitchen", On.STORE, "fat", 4, Per.DAY), rate("tallow", On.STORE, "lamp_nights", 6, Per.NIGHT, when=turned))
    assert a_day(made, OPEN, fat=10, lamp_nights=2) == {"fat": 14, "lamp_nights": 2}
    assert a_day(made, {**OPEN, (Fact.SEEN, "fog_turn"): True}, fat=10, lamp_nights=2) == {"fat": 14, "lamp_nights": 8}


def test_the_real_kitchen_fills_both(made: Catalogue) -> None:
    before: dict[Name, Value] = {**{(Fact.OPENED, s.id): True for s in made.stretches if s.act <= 3 or s.id == "iv-5"},
                                 (Fact.SEEN, "first_shift"): True, (Fact.STATE, "o_kitchen"): "renderer"}
    after = {**before, (Fact.SEEN, "fog_turn"): True}
    old, new = (a_day(made, facts, fat=200, lamp_nights=30) for facts in (before, after))
    plain = a_day(made, {**after, (Fact.STATE, "o_kitchen"): "stewpot"}, fat=200, lamp_nights=30)
    assert old["fat"] == new["fat"] and old["lamp_nights"] == 30
    assert new["lamp_nights"] - plain["lamp_nights"] == 12 - 6
    cooking = {**after, (Fact.DONE, "hang_pot"): True}
    hour = went(begun(holding(fat=20, meals=0, roots=100, meat=100, dry_wood=100), made, cooking, {"pot_fat": 1}), 1)
    rates = (made.effects[EffectId(f"iii-1/{r}")].amount for r in ("r_pot_yield_fat", "r_fat_pot_wants", "r_fat_salve_wants"))
    makes, *wants = (amount for amount in rates if isinstance(amount, Fraction))
    assert there(hour.economy, "fat") == 20 + makes + sum(wants, Fraction(0)) > 20


def test_a_night_takes_its_amount_evenly_and_to_the_last_unit() -> None:
    uses = [rate("lamps", On.NEED, "fat", 7, Per.NIGHT), rate("salve", On.NEED, "fat", "2/3", Per.NIGHT), rate("pot", On.NEED, "fat", 5, Per.DAY)]
    made = small(*uses)
    loop = went(begun(holding(fat=30), made), 12)
    assert there(loop.economy, "fat") == Fraction(30) - Fraction(5, 2)
    assert there(went(loop, 6).economy, "fat") == Fraction(30) - Fraction(15, 4) - Fraction(23, 6)
    assert a_day(made, OPEN, fat=30) == {"fat": Fraction(30) - 5 - 7 - Fraction(2, 3)}
    assert a_day(made, OPEN, fat=6) == {"fat": 0}


def test_what_the_night_brings_comes_in_one_go_at_dawn() -> None:
    made = small(rate("lamps", On.NEED, "fat", 6, Per.NIGHT), rate("scraps", On.STORE, "fat", 2, Per.NIGHT))
    assert there(went(begun(holding(fat=9), made), 24).economy, "fat") == 3
    assert a_day(made, OPEN, fat=9) == {"fat": 5} and a_day(made, OPEN, fat=3) == {"fat": 2}


def test_what_spares_a_use_spares_it_all_night() -> None:
    """A need below none is no gift at dawn: the lamps want that much less."""
    made = small(rate("lamps", On.NEED, "fat", 6, Per.NIGHT), rate("held", On.NEED, "fat", -3, Per.NIGHT))
    assert there(went(begun(holding(fat=9), made), 18).economy, "fat") == Fraction(15, 2)
    assert a_day(made, OPEN, fat=3) == {"fat": 0}


def drawn(loop: Loop, store: str) -> dict[str, Fraction]:
    return {str(x.source): -x.gets for x in loop.now().table.lines if x.store == store and x.want < 0}


def test_a_scarce_store_is_shared_by_the_hour_and_by_the_night() -> None:
    made = small(rate("pot", On.NEED, "fat", 2), rate("lamps", On.NEED, "fat", 12, Per.NIGHT), rate("rendered", On.STORE, "fat", 1))
    loop = went(begun(holding(fat=0), made), Fraction(119, 10))
    assert drawn(loop, "fat") == {"pot": 1}
    for hours in (Fraction(1, 10), 6, Fraction(59, 10)):
        assert drawn(went(loop, hours), "fat") == {"pot": Fraction(1, 2), "lamps": Fraction(1, 2)}


COLONY = "iii-1/r_colony_fat"
YARD: dict[Name, Value] = {(Fact.OPENED, "iii-1"): True, (Fact.SEEN, "first_shift"): True, (Fact.DONE, "first_face"): True,
                           (Fact.STATE, "o_kitchen"): "stewpot", (Fact.STATE, "colony_way"): "lit"}


def test_the_real_yard_takes_its_whole_night(made: Catalogue) -> None:
    plain = a_day(made, {**YARD, (Fact.STATE, "colony_way"): "out"}, fat=200)
    assert plain["fat"] - a_day(made, YARD, fat=200)["fat"] == 12


def test_the_real_yard_has_its_equal_part_and_the_rest_goes_down_the_list(made: Catalogue) -> None:
    cooking = {**YARD, (Fact.OPENED, "i-1"): True, (Fact.OPENED, "i-7"): True, (Fact.DONE, "hang_pot"): True}
    empty = holding(fat=0, meals=0, roots=100, meat=100)
    by_day, by_night = (drawn(begun(replace(empty, time=at), made, cooking, {"pot_stew": "3/4"}), "fat") for at in (0, 12 * HOUR))
    assert COLONY not in by_day and by_night.keys() == {*by_day, COLONY}
    assert sum(by_night.values()) == sum(by_day.values()) == Fraction(3, 2)
    lamps, pot, salve = (f"iii-1/r_fat_{use}" for use in ("galleries", "pot_wants", "salve_wants"))
    assert by_night == {COLONY: Fraction(3, 8), lamps: 1, pot: Fraction(1, 8), salve: 0}, "the yard is on no list: a fourth is its own"


def test_a_gift_at_midnight_is_used_from_then_on() -> None:
    made = small(*(rate(name, On.NEED, "fat", 12, Per.NIGHT) for name in ("camp", "gate")))
    loop = went(begun(holding(fat=0), made), 19)
    given = apply(loop.economy, made, facts_of(made, OPEN), (Move(ALWAYS, StoreId("fat"), Fraction(30), False),)).economy
    assert drawn(begun(given, made), "fat") == {"camp": 1, "gate": 1}
    assert there(went(begun(given, made), 5).economy, "fat") == 20


def test_two_days_of_wood_are_two_nights_of_the_fires_that_burn_by_night() -> None:
    made = small(rate("hearth", On.NEED, "dry_wood", 1), rate("home", On.NEED, "dry_wood", 2, Per.NIGHT), counts=("wood_lean",))
    assert [counted(begun(holding(dry_wood=n), made), "wood_lean") for n in (51, 52)] == [True, False]
    in_the_dark = [went(begun(holding(dry_wood=n), made), 13) for n in (65, 66)]
    assert [counted(loop, "wood_lean") for loop in in_the_dark] == [True, False]


def test_a_sheet_comes_clear_for_each_day_lit_and_part_of_one_waits_out_the_dark() -> None:
    way, wall = (Fact.STATE, "lit_way"), (Fact.STATE, "wall_sheets")
    made = small(rate(R_LIT_SHEETS, On.YIELD, "old_paper", 1, Per.DAY, when=Atom(*way, Op.IS, "lit"), unit="map_sheets"))
    lit: dict[Name, Value] = {**OPEN, way: "lit", wall: 1}
    assert through(Played(holding(), made, lit), 10 * DAY).given[wall] == 5
    first = through(Played(holding(), made, lit), DAY * 3 // 2)
    dark = through(Played(first.economy, made, {**first.given, way: "dark"}), 5 * DAY)
    again = through(Played(dark.economy, made, {**dark.given, way: "lit"}), 5 * DAY + DAY // 2 - 1)
    assert (first.given[wall], dark.given[wall], again.given[wall]) == (2, 2, 2)
    assert through(again, 5 * DAY + DAY // 2).given[wall] == 3
