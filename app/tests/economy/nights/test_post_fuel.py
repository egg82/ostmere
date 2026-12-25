"""The post's own store of fuel: its nights, its carts, and the town's charcoal after them (EN117 to EN119)."""
from collections.abc import Mapping
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import EffectId, StateId
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.settling.alike import Known
from ashfall_app.economy.state import CardState, Economy
from ashfall_app.economy.steps import Dawn, Firing, apply, dawn, measure, run
from ashfall_app.economy.stores import put, stocked
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from tests.economy.small import there
from tests.economy.towns import facts_of, holding

DAY, HALF = 86_400, 43_200
type Facts = Mapping[Name, Value]


def state(**values: Value) -> Facts:
    return {(Fact.STATE, name): value for name, value in values.items()}


HELD: Facts = {(Fact.OPENED, "iii-5"): True, **state(seam="held", post_way="keep", nicholas_is="post", fuel_way="one", season="clear", post_short=True, kept=True)}
NEWS: Facts = {**HELD, (Fact.SEEN, "news"): True}
SOLD: Facts = {**NEWS, (Fact.SEEN, "sold"): True, **state(kept=False)}
LESSER: Facts = {(Fact.OPENED, "iii-4"): True, (Fact.DONE, "far_anchor"): True, (Fact.SEEN, "working_stands"): True, **state(lists_on=True, anchor_at="forge", post_order="low")}
RAID: Facts = {(Fact.OPENED, "ii-5"): True, (Fact.SEEN, "raid_2"): True}


def new(made: Catalogue, **stores: int) -> Economy:
    return stocked(replace(holding(**stores), dusk=HALF), made)


def day(made: Catalogue, economy: Economy, facts: Facts, robbed: bool = False) -> Economy:
    """What there is to do at once, and then the dawn that ends the day. With `robbed`, a whole raid is owed at it."""
    known = facts_of(made, {**facts, **RAID} if robbed else facts)
    economy = apply(economy, made, known, (Firing(),)).economy
    time = economy.time + DAY
    if robbed:
        economy = replace(economy, raids=replace(economy.raids, due_part={"road": 999_999}))
    stores = {s: put(seg.start_value, time) for s, seg in economy.stores.items()}
    return dawn(replace(economy, time=time, stores=stores), made, known, frozenset({Dawn.SEEN_WEEK}) if robbed else frozenset(), 1).economy


def days(made: Catalogue, economy: Economy, *each: Facts) -> list[Economy]:
    out = [economy]
    for facts in each:
        out.append(day(made, out[-1], facts))
    return out[1:]


def fuel(economies: list[Economy]) -> list[int]:
    return [int(there(e, "post_fuel")) for e in economies]


def said(made: Catalogue, economy: Economy, facts: Facts) -> tuple[Value, Value]:
    now = measure(economy, made, facts_of(made, facts))
    return now[StateId("nights_left")], now[StateId("post_dry")]


FILM: Facts = {(Fact.OPENED, "iii-1"): True, (Fact.SEEN, "first_shift"): True, (Fact.SEEN, "post_stands"): True, **state(season="still")}


def test_between_the_hold_and_the_news_one_night_burns(made: Catalogue) -> None:
    start = new(made, charcoal=900)
    out = days(made, start, *[HELD] * 10)
    assert fuel([start, *out]) == [672] + [512] * 10 and there(out[-1], "charcoal") == 900
    assert said(made, out[-1], NEWS) == (3, False)


@pytest.mark.parametrize(("way", "left"), [("one", [448, 384, 320, 256]), ("two", [544, 576, 608, 640]),
                                           ("peat", [410, 308, 206, 104]), ("none", [352, 192, 32, 32])])
def test_each_order_feeds_the_post_the_day_after(made: Catalogue, way: str, left: list[int]) -> None:
    """The last night without carts would be short, and waits."""
    facts = {**NEWS, **state(fuel_way=way)}
    held = days(made, new(made, charcoal=900, peat=900), HELD)[-1]
    out = days(made, held, *[facts] * 4)
    assert fuel(out) == left and said(made, held, facts) == (3, way == "none")
    assert there(out[-1], "charcoal") == {"one": 516, "two": 132, "peat": 900, "none": 900}[way]
    assert [said(made, e, facts)[0] for e in out] == [min(4, n // 160) for n in left]


@pytest.mark.parametrize(("way", "has", "left", "sent"), [("one", 900, 804, 96), ("one", 40, 0, 40), ("two", 900, 708, 192),
                                                          ("two", 100, 0, 100)])
def test_a_cart_is_filled_out_of_the_towns_charcoal_as_it_leaves(made: Catalogue, way: str, has: int, left: int, sent: int) -> None:
    facts = {**NEWS, **state(fuel_way=way)}
    held = days(made, new(made, charcoal=has), HELD)[-1]
    gone = apply(held, made, facts_of(made, facts), (Firing(), Firing())).economy
    assert there(gone, "charcoal") == left and [load.amount for load in gone.loads] == [units(sent)]


@pytest.mark.parametrize(("has", "left", "brings"), [(900, 804, 58), (96, 0, 58), (40, 0, 24), (0, 0, 0)])
def test_a_cart_of_peat_costs_the_town_the_peat_it_carries(made: Catalogue, has: int, left: int, brings: int) -> None:
    facts = {**NEWS, **state(fuel_way="peat")}
    held = days(made, new(made, peat=has), HELD)[-1]
    gone = apply(held, made, facts_of(made, facts), (Firing(),)).economy
    assert there(gone, "peat") == left and sum(load.amount for load in gone.loads) == units(brings)


def test_the_towns_peat_goes_with_the_cart_and_not_by_the_hour(made: Catalogue) -> None:
    held = days(made, new(made, peat=900), HELD)[-1]
    known = facts_of(made, {**NEWS, **state(fuel_way="peat")})
    gone = apply(held, made, known, (Firing(),)).economy
    assert there(run(gone, made, known, gone.time + DAY // 2, 1).economy, "peat") == 804


def test_a_robbed_cart_is_lost_to_the_town_and_the_raid_takes_nothing_more(made: Catalogue) -> None:
    held = days(made, new(made, charcoal=900), HELD)[-1]
    one = day(made, held, NEWS, robbed=True)
    assert there(one, "charcoal") == 804 and there(one, "post_fuel") == 352


@pytest.mark.parametrize(("way", "has", "dry"), [("one", {"charcoal": 900}, False), ("one", {"charcoal": 100}, True),
                                                 ("peat", {"peat": 900}, False),
                                                 ("peat", {"peat": 96}, True), ("two", {"charcoal": 192}, False),
                                                 ("one", {"charcoal": 200}, False)])  # Dry, if a load were taken off twice (667).
def test_no_cart_is_looked_for_that_the_town_cant_fill(made: Catalogue, way: str, has: Mapping[str, int], dry: bool) -> None:
    facts = {**NEWS, **state(fuel_way=way)}
    held = days(made, new(made, **has), HELD)[-1]
    assert said(made, held, facts) == (3, dry)


def test_a_cart_on_the_road_gets_there_though_the_order_is_stopped(made: Catalogue) -> None:
    held = days(made, new(made, charcoal=96), HELD)[-1]
    left = apply(held, made, facts_of(made, NEWS), (Firing(),)).economy
    stopped = {**NEWS, **state(fuel_way="none")}
    assert fuel(days(made, left, *[stopped] * 3)) == [448, 288, 128] and said(made, left, stopped) == (3, True)


def test_a_cart_that_was_taken_never_comes(made: Catalogue) -> None:
    held = days(made, new(made, charcoal=900), HELD)[-1]
    one = day(made, held, NEWS, robbed=True)
    two = day(made, one, NEWS, robbed=True)
    assert fuel([one, two]) == [352, 192] and there(two, "charcoal") == 708
    assert [said(made, e, NEWS) for e in (one, two)] == [(2, False), (1, True)]


@pytest.mark.parametrize(("season", "more", "takes"), [("still", {}, 64), ("clear", LESSER, 64),
                                                       ("drift", LESSER, 16)])
def test_what_a_night_takes(made: Catalogue, season: str, more: Facts, takes: int) -> None:
    facts = {**NEWS, **state(season=season, fuel_way="none"), **more}
    out = days(made, new(made), {**HELD, **facts, (Fact.SEEN, "news"): False}, facts)
    assert fuel(out) == [672 - takes, 672 - 2 * takes]


@pytest.mark.parametrize("more", [{(Fact.OPEN, "o_far"): True}, state(o_far="ash", anchor_at="forge")])
def test_no_night_burns_while_the_far_stone_is_asked_about(made: Catalogue, more: Facts) -> None:
    facts = {**NEWS, **state(fuel_way="none")}
    held = days(made, new(made), HELD)[-1]
    assert fuel(days(made, held, {**facts, **more}, facts)) == [512, 352]


def test_the_night_that_fails_waits_for_its_scene(made: Catalogue) -> None:
    facts = {**NEWS, **state(fuel_way="none")}
    out = days(made, new(made, charcoal=900), HELD, *[facts] * 6)
    assert fuel(out)[-3:] == [32, 32, 32] and said(made, out[-1], facts) == (0, True)
    last = {**facts, (Fact.SEEN, "last_night"): True}
    gone = day(made, out[-1], last)
    assert there(gone, "post_fuel") == 0 and there(gone, "charcoal") == 900 and said(made, gone, last) == (0, True)


@pytest.mark.parametrize("after", [SOLD, {**NEWS, **state(nicholas_is="dead", kept=False)},
                                   {**NEWS, (Fact.OPENED, "iii-6"): True, **state(post_way="home", post_relit=True, kept=False, fuel_way="none")}])
def test_after_the_carts_the_town_feeds_the_fire(made: Catalogue, after: Facts) -> None:
    held = days(made, new(made, charcoal=300), HELD)[-1]
    out = days(made, held, *[after] * 6)
    assert fuel(out) == [352, 192, 32, 0, 0, 0] and [there(e, "charcoal") for e in out] == [300, 300, 300, 172, 12, 0]
    assert not out[-1].loads and said(made, out[-1], after)[1] is False


def test_a_trip_of_the_players_brings_a_load(made: Catalogue) -> None:
    held = days(made, new(made), HELD)[-1]
    for way, gives in (("one", 96), ("peat", 58)):
        facts = {**NEWS, **state(fuel_way=way, fuel_trips=1)}
        card = made.cards[CardId("carry_fuel")]
        cards = {card.id: replace(CardState(), owed=True)}
        assert there(apply(replace(held, cards=cards), made, facts_of(made, facts), (Firing(),)).economy, "post_fuel") == 512 + gives


def test_a_save_from_before_the_store_starts_where_the_story_is(made: Catalogue) -> None:
    old = replace(holding(charcoal=900), dusk=HALF)
    at: Mapping[str, Facts] = {"before": {}, "held": HELD, "news": NEWS}
    begun = {name: apply(stocked(old, made), made, facts_of(made, facts), (Firing(),)).economy for name, facts in at.items()}
    assert {name: int(there(e, "post_fuel")) for name, e in begun.items()} == {"before": 672, "held": 672, "news": 512}


def test_the_posts_meals_are_its_own(made: Catalogue) -> None:
    start = new(made, meals=30)
    after = day(made, start, FILM)
    assert there(start, "post_meals") == 105 and there(after, "post_meals") == 105 and there(after, "meals") == 3.75


@pytest.mark.parametrize("meals", [10, 0])
def test_what_the_town_cant_make_up_is_taken_from_nowhere(made: Catalogue, meals: int) -> None:
    out = days(made, new(made, meals=meals), FILM, FILM)
    assert [(there(e, "post_meals"), there(e, "meals")) for e in out] == [(105, 0), (105, 0)]


def test_once_the_posts_stores_are_washed_nothing_is_made_up(made: Catalogue) -> None:
    after = day(made, new(made, meals=30), {**FILM, (Fact.DONE, "post_wash"): True})
    assert there(after, "post_meals") == 105 and there(after, "meals") == 30


def test_a_town_isnt_taken_for_one_with_another_store_at_the_post(made: Catalogue) -> None:
    loop = Loop(days(made, new(made), HELD)[-1], made, facts_of(made, NEWS))
    at = loop.now()
    economy, stands = at.town.economy, at.town.facts.stands
    known = Known(stands, {}, ((economy, at),))
    less = replace(economy, stores={**economy.stores, StoreId("post_fuel"): put(units(500), economy.time)})
    assert known.like(economy) and not known.like(less)


def test_the_first_cart_adds_nothing_to_either_store(made: Catalogue) -> None:
    paid = apply(new(made, meals=30), made, facts_of(made, {(Fact.OPENED, "ii-4"): True, (Fact.SEEN, "post_stands"): True}),
                 (made.effects[EffectId("ii-4/first_cart/pays/0")],)).economy
    assert (there(paid, "post_meals"), there(paid, "meals")) == (105, 30)


def test_one_step_is_the_same_as_many_over_several_dawns(made: Catalogue) -> None:
    known, ends = facts_of(made, NEWS), list[Economy]()
    for parts in (1, 6):
        economy = days(made, new(made, charcoal=900), HELD)[-1]
        for _ in range(4):
            start = economy.time
            for n in range(1, parts + 1):
                economy = run(economy, made, known, start + n * DAY // parts, 1).economy
            economy = dawn(economy, made, known, frozenset(), 1).economy
        ends.append(economy)
    assert ends[0] == ends[1]
    assert fuel(ends) == [256, 256] and [there(e, "charcoal") for e in ends] == [516, 516]


def test_what_is_eaten_there_is_said_by_the_rates_scope(made: Catalogue) -> None:
    second = replace(made.effects[EffectId("iii-5/r_post_clamp_cold")], id=EffectId("iii-5/another_clamp"))
    two = replace(made, effects={**made.effects, second.id: second})
    facts = {**NEWS, **state(fuel_way="none")}
    assert fuel(days(two, new(two), HELD, facts)) == [544, 416]
