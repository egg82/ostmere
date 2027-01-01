"""What a rate on a card's yield does to a hand-hour on it, whoever's it is (format.md, "Standing cards" and "Rates")."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Fact, Not
from ashfall_app.design.effects import CardTarget, Do, Effect, On, Per, PlaceTarget, StoreTarget, Target
from ashfall_app.design.ids import EffectId, PlaceId
from ashfall_app.economy.hands.gives import on_a_card
from ashfall_app.economy.owners import owing
from ashfall_app.economy.plan import plan_of
from ashfall_app.economy.steps import apply
from ashfall_app.engine.core.ids import CardId, StoreId
from tests.economy.small import HOUR, OPEN, Number, begun, card, line, rate, small, there, went
from tests.economy.towns import facts_of, holding

MINE = line("mine", {"ore": 6})
POT = line("pot", {"meals": 6, "fat": "1/2"}, {"roots": 2})


def on(name: str, store: str, amount: Number, op: Do = Do.TIMES, per: Per = Per.STANDING, unit: str | None = None,
       within: tuple[Target, ...] = (), used: str | None = None) -> Effect:
    each = (StoreTarget(StoreId(used)),) if used else ()
    return replace(rate(name, On.YIELD, store, amount, per, op, within=within, unit=unit), each=each)


def an_hour_of(work: Card, *rates: Effect, hands: Number = 1, start: int = 0) -> dict[str, Fraction]:
    """What an hour moves, in a town with 30 of what the card takes and dusk at 12."""
    assert work.standing
    takes = {str(s): 30 for s, _ in work.standing.takes}
    loop = went(begun(replace(holding(start, **takes), dusk=12 * HOUR), small(*rates, cards=(work,)), hands={work.id: hands}), 1)
    return {str(s): there(loop.economy, s) - takes.get(s, 0) for s in loop.economy.stores}


def test_a_rate_multiplies_what_every_hand_hour_makes() -> None:
    assert an_hour_of(MINE, on("a", "ore", "1/2"))["ore"] == 3
    assert an_hour_of(MINE, on("a", "ore", "1/2"), hands=2)["ore"] == 6


def test_two_that_multiply_do_so_one_after_the_other() -> None:
    assert an_hour_of(MINE, on("a", "ore", "1/2"), on("b", "ore", "3/2"))["ore"] == Fraction(9, 2)


def test_a_share_is_taken_from_what_the_one_before_left() -> None:
    """i-2/r_fog_wall: "taken from what is left after" the other."""
    shares = on("a", "ore", "1/4", Do.TAKE, unit="fraction"), on("b", "ore", "1/2", Do.TAKE, unit="fraction")
    assert an_hour_of(MINE, *shares)["ore"] == an_hour_of(MINE, *reversed(shares))["ore"] == Fraction(9, 4)


@pytest.mark.parametrize("turned", [False, True])
def test_a_rate_that_sets_it_replaces_it_and_the_others_act_on_that(turned: bool) -> None:
    """ "A rate that sets the same thing replaces it and is never a second income." """
    rates = on("a", "ore", 4, Do.SET), on("b", "ore", "1/2")
    assert an_hour_of(MINE, *(reversed(rates) if turned else rates))["ore"] == 2


def test_where_two_set_it_the_latest_in_the_story_does() -> None:
    assert an_hour_of(MINE, on("a", "ore", 4, Do.SET), on("b", "ore", 5, Do.SET))["ore"] == 5


def test_an_hour_never_makes_less_than_none() -> None:
    got = an_hour_of(POT, on("a", "meals", 7, Do.TAKE))
    assert (got.get("meals", 0), got["roots"]) == (0, 0)


@pytest.mark.parametrize("turned", [False, True])
def test_the_steps_come_in_the_sheets_order(turned: bool) -> None:
    """Set 4, add 3 and take 1, times 5 and divided by 2, less a tenth: each off what the one before left."""
    rates = (on("a", "ore", "1/10", Do.TAKE, unit="fraction"), on("b", "ore", 5), on("c", "ore", 2, Do.DIVIDE),
             on("d", "ore", 3, Do.ADD), on("e", "ore", 1, Do.TAKE), on("f", "ore", 4, Do.SET))
    assert an_hour_of(MINE, *(reversed(rates) if turned else rates))["ore"] == Fraction(27, 2)


def test_what_each_thing_used_adds_goes_in_before_what_multiplies() -> None:
    """i-7/r_fat_made's kind, under a rate that multiplies and a share: half a fat and a quarter for each of 12 roots."""
    added = replace(on("made", "fat", "1/4", Do.ADD, Per.USED, within=(CardTarget(CardId("pot")),)), each=(StoreTarget(StoreId("roots")),))
    got = an_hour_of(POT, added, on("a", "fat", 3), on("b", "fat", "1/10", Do.TAKE, unit="fraction"))
    assert got["fat"] == Fraction(189, 20)


def test_a_share_that_is_used_goes_all_day_and_leaves_what_the_card_takes() -> None:
    burnt = on("a", "meals", "1/10", Do.TAKE, Per.USED, "fraction", used="meals")
    for start in (0, 12 * HOUR):
        less = an_hour_of(POT, burnt, start=start)
        assert (less["meals"], less["roots"]) == (Fraction(27, 5), -12)


def test_it_reaches_the_cards_its_scope_names_and_no_other() -> None:
    other = line("hill", {"ore": 6})
    half = on("a", "ore", "1/2", within=(CardTarget(CardId("mine")),))
    assert an_hour_of(MINE, half)["ore"] == 3
    assert an_hour_of(other, half)["ore"] == 6
    assert an_hour_of(line("pot_two", {"meals": 6}), on("a", "meals", "1/2", within=(PlaceTarget(PlaceId("game:pot")),)))["meals"] == 3
    assert an_hour_of(MINE, on("a", "ore", "1/2", within=(StoreTarget(StoreId("ore")),)))["ore"] == 3


def test_it_leaves_what_else_the_card_makes() -> None:
    lean = an_hour_of(POT, on("a", "fat", 0, Do.SET))
    assert (lean["meals"], lean["roots"], lean.get("fat", 0)) == (6, -12, 0)


def test_what_an_hour_takes_goes_by_what_it_makes() -> None:
    """ "`takes` is per item made of the first thing in `makes`, not per hand-hour." """
    more = an_hour_of(POT, on("a", "meals", "5/4"))
    assert (more["meals"], more["roots"], more["fat"]) == (Fraction(15, 2), -15, Fraction(1, 2))


@pytest.mark.parametrize("used", ["roots", "meals"])
def test_one_that_is_used_is_of_each_thing_that_goes_in_or_comes_out(used: str) -> None:
    """i-7/r_smoke_roots: "times the meals a root makes". The roots of an hour are what they were."""
    less = an_hour_of(POT, on("a", "meals", "4/5", per=Per.USED, used=used))
    assert (less["meals"], less["roots"]) == (Fraction(24, 5), -12)


def test_one_that_is_used_asks_for_a_card_that_uses_it() -> None:
    assert an_hour_of(POT, on("a", "meals", "4/5", per=Per.USED, used="meat"))["meals"] == 6


@pytest.mark.parametrize(("seen", "meals"), [(False, Fraction(33, 5)), (True, 6)])
def test_one_that_takes_over_stands_alone(seen: bool, meals: Fraction) -> None:
    """ii-4/r_fat_over, "once the Still that the bear's fat was for is over", takes over i-4/r_fat_still."""
    still = on("still", "meals", "11/10", per=Per.USED, used="meals")
    over = replace(on("over", "meals", 1, per=Per.USED, used="meals"), takes_over=(still.id,), when=ALWAYS if seen else Not(ALWAYS))
    assert an_hour_of(POT, still, over)["meals"] == meals


def test_the_real_fat_is_taken_over_once_its_still_is_past(made: Catalogue) -> None:
    assert made.effects[EffectId("ii-4/r_fat_over")].takes_over == ("i-4/r_fat_still",)


def test_a_share_by_night_goes_in_the_dark_alone() -> None:
    burnt = on("a", "ore", "1/10", Do.TAKE, Per.NIGHT, "fraction")
    assert an_hour_of(MINE, burnt)["ore"] == 6
    assert an_hour_of(MINE, burnt, start=12 * HOUR)["ore"] == Fraction(27, 5)


def test_a_card_that_works_by_itself_gives_by_the_same_rates() -> None:
    wall = line("wall", {"dry": 1})
    assert wall.standing
    wall = replace(wall, standing=replace(wall.standing, by_itself=Fraction(6)))
    assert an_hour_of(wall, on("a", "dry", "1/4", Do.TAKE, unit="fraction"), hands=0)["dry"] == Fraction(9, 2)


def test_a_rate_for_each_time_a_card_finishes_multiplies_what_it_pays() -> None:
    walk, gift = (CardTarget(CardId("walk")),), rate("gift", On.YIELD, "wood", 24, Per.ONCE)
    less = replace(rate("a", On.YIELD, "wood", "3/4", Per.EACH, Do.TIMES), each=walk)
    made = small(less, cards=(replace(card("walk"), pays=((gift, None),)),))
    assert [there(apply(holding(), made, facts_of(made, OPEN), (paid,)).economy, "wood")
            for paid in (gift, replace(gift, id=EffectId("other")))] == [18, 24]


def test_one_that_reaches_no_card_is_owed() -> None:
    assert owing(small(on("a", "ore", 2), cards=(MINE,))) == {}
    assert owing(small(on("a", "iron", 2), cards=(MINE,))) == {(On.YIELD, "times"): 1}


ORE, POTS = {"dig_ore", "dig_ore_iron"}, {"cook_pot", "pot_smoke", "pot_stew", "pot_fat"}
REACHES = {
    "i-2/r_fog_wall": {"drying_wall"}, "i-2/r_mary_wall": {"drying_wall"}, "i-3/r_drift_hunt": {"walk_snares"}, "i-6/r_knot": {"walk_snares"},
    "i-3/r_drift_dig": {"dig_roots"}, "i-4/r_fat_still": POTS, "ii-4/r_fat_over": POTS, "i-5/r_lamp_meals": POTS, "i-7/r_smoke_roots": {"pot_smoke"},
    "i-7/r_stew_meals": {"pot_stew"}, "i-7/r_stew_lamp": {"pot_stew"}, "i-7/r_fat_meat": {"pot_fat"}, "iii-1/r_pot_yield_plain": POTS, "iii-1/r_pot_yield_fat": {"pot_fat"},
    "iii-1/r_pot_yield_smoke": {"pot_smoke"}, "iii-1/r_pot_yield_stew": {"pot_stew"},
    "iii-7/r_children_burnt": POTS, "iii-7/r_table_meat": {"smoke_meat"}, "iii-7/r_table_no_meat": {"smoke_meat"}, "iii-1/r_ore_day": ORE, "iii-3/r_air_shut": ORE,
    "ii-7/r_rope_half": ORE, "iii-1/r_rope_whole": ORE,
    "iii-3/r_lewis_mine": ORE, "iii-5/r_gallery_low": ORE, "iv-4/r_down_ore": ORE, "iv-1/r_deep_lewis_forge": {"make_iron"},
    "iii-9/r_drop_stone": {"dig_stone"}, "iii-9/r_great_stone": {"dig_stone"}, "iii-9/r_two_stone": {"dig_stone"}}
"""From the words of each rate."""
SET_AN_HOUR = {**{f"i-6/r_near_{how}": {"dig_roots"} for how in ("full", "thin", "gone")}, "iii-2/r_clay_dig": {"dig_clay"},
               "iii-2/r_iron_rate": {"make_iron"}, "iii-2/r_axe_wood": {"fell_timber_iron"}, "iii-9/r_quarry_cut": {"dig_stone"}}
"""The speeds that say so many an hour of work (limits/kinds.an_hour_set)."""


def test_each_real_rate_reaches_the_cards_it_names(made: Catalogue) -> None:
    found: dict[str, set[str]] = {}
    for which, rates in plan_of(made).on_card.items():
        for e in rates:
            found.setdefault(e.id, set()).add(which)
    assert found == REACHES | {"i-3/r_drift_pelts": {"walk_snares"}, "iii-5/r_home_charwood": {"fetch_charwood"},
                               "iii-5/r_home_poles": {"fell_long_poles"}, "iii-6/r_relit_poles": {"fell_long_poles"}, "v-5/r_open_poles": {"fell_long_poles"}} | SET_AN_HOUR
    assert all(on_a_card(made.effects[EffectId(name)]) for name in REACHES)


def test_the_real_walks_bring_what_their_rates_say(made: Catalogue) -> None:
    on_pay = {pay: [e.id for e in rates] for pay, rates in plan_of(made).on_pay.items()}
    walks = [pay.id for c in made.cards.values() if c.id.startswith("walk_") and c.standing is None for pay, _ in c.pays
             if StoreTarget(StoreId("charwood")) in pay.reaches]
    melt = {pay.id: ["iii-5/r_melt_small"] for pay, _ in made.cards[CardId("hunt_melt")].pays}
    assert len(walks) == 7 and len(melt) == 2 and on_pay == {pay: ["ii-1/r_walk_stew", "ii-7/r_dog_nose", "ii-7/r_way_party"] for pay in walks} | melt


@pytest.mark.parametrize(("days", "brought"), [(None, 18), (0, 0), (1, 18)], ids=["before", "that day", "past the next dawn"])
def test_the_real_quarry_brings_nothing_for_the_rest_of_one_day(made: Catalogue, days: int | None, brought: int) -> None:
    """iii-9 line 6: "times the stones that the quarry brings in, until the next dawn" (513), and what is dressed goes on."""
    fell = {} if days is None else {(Fact.SEEN, "bank_drops"): True, (Fact.DAYS, "bank_drops"): days}
    facts = {**{(Fact.OPENED, stretch): True for stretch in ("i-1", "iii-2", "iii-4", "iii-9")}, (Fact.SEEN, "carried_up"): True,
             (Fact.SEEN, "door_shut"): True, **fell}
    start = holding(stones=30)
    assert there(went(begun(start, made, facts, hands={"dig_stone": 1}), 1).economy, "stones") == 30 + brought
    assert there(went(begun(start, made, facts, hands={"dress_stone": 1}), 1).economy, "cut_stone") == 6
