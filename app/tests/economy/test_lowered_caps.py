"""A cap that is lowered takes nothing out of the store: what is over it stays until it is used, and nothing more comes in till then
(format.md, "Rates")."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.effects import Do, Effect, On, Per
from ashfall_app.design.ids import EffectId, PersonId
from ashfall_app.economy.loop import Instant
from ashfall_app.economy.shares import Worker
from ashfall_app.economy.state import Economy
from ashfall_app.economy.stores import cap
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from tests.economy.small import HOUR, OPEN, Asks, Number, Played, begun, card, line, rate, small, there, through, went
from tests.economy.test_full_stores import pile, waiting
from tests.economy.towns import holding


def lowered(store: str = "stone", to: Number = 10) -> Effect:
    return rate(f"low_{store}", On.CAP, store, to, Per.STANDING, Do.SET)


def fall(much: Number, store: str = "stone") -> Effect:
    return rate("fall", On.STORE, store, much)


def used(much: Number, store: str = "stone", name: str = "used") -> Effect:
    return rate(name, On.NEED, store, much)


@pytest.mark.parametrize("falls", [2, 3, 5])
def test_what_is_over_is_used_and_nothing_comes_in_till_then(falls: int) -> None:
    loop = went(begun(holding(stone=30), small(lowered(), fall(falls), used(3))), 5)
    assert there(loop.economy, "stone") == 15
    assert there(went(loop, 5).economy, "stone") == (10 if falls >= 3 else 10 - Fraction(10, 3))


def test_with_nothing_used_it_stays() -> None:
    assert there(went(begun(holding(stone=30), small(lowered(), fall(2))), 50).economy, "stone") == 30


def test_what_another_need_is_spared_doesnt_come_in_and_still_counts() -> None:
    loop = went(begun(holding(stone=30), small(lowered(), fall(4), used(5), used(-3, name="spared"))), 5)
    assert there(loop.economy, "stone") == 20


@pytest.mark.parametrize("stone", [10, 30])
def test_more_spared_than_is_asked_fills_nothing(stone: int) -> None:
    loop = went(begun(holding(stone=stone), small(lowered(), used(1), used(-3, name="spared"))), 5)
    assert there(loop.economy, "stone") == stone


def test_with_more_spared_than_is_asked_a_full_store_wastes_no_more_hands_than_there_are() -> None:
    made = small(lowered(), used(1), used(-3, name="spared"), cards=(line("dig", {"stone": 2}),))
    table = begun(holding(stone=10), made, hands={"dig": 1}).now().table
    assert 0 < table.wasted[CardId("dig")] <= 1 and all(x.gets >= 0 for x in table.lines if x.source == "dig")


def test_what_comes_in_goes_to_the_piles_that_want_it() -> None:
    made = small(lowered(), fall(2), used(3), cards=(waiting("wall", 10),))
    loop = went(begun(holding(stone=30), made), 3)
    assert (there(loop.economy, "stone"), pile(loop.economy, "wall")) == (21, 6)
    assert (there(went(loop, 3).economy, "stone"), pile(loop.economy, "wall")) == (12, 10)


def test_a_card_that_takes_something_works_on_for_a_pile() -> None:
    made = small(lowered("plank"), used(2, "plank"), cards=(line("saw", {"plank": 2}, {"log": 3}), replace(card("wall", {"plank": 10}),
                                                                                                         needs=waiting("w", 1).needs)))
    loop = went(begun(holding(plank=30, log=36), made, hands={"saw": 1}), 3)
    assert (there(loop.economy, "plank"), pile(loop.economy, "wall", "plank"), there(loop.economy, "log")) == (24, 6, 18)


def test_a_card_that_takes_something_stands_still_and_its_hands_go_on() -> None:
    cards = (line("saw", {"plank": 2}, {"log": 3}), line("dig", {"clay": 1}))
    both = Worker(((PersonId("a"), Fraction(2)),), ({CardId("saw"): Fraction(1, 2), CardId("dig"): Fraction(1, 2)},))
    made = small(lowered("plank"), used(2, "plank"), cards=cards)
    loop = went(Played(holding(plank=30, log=36), made, OPEN, Asks(lambda _: (both,))), 10)
    assert (there(loop.economy, "plank"), there(loop.economy, "log"), there(loop.economy, "clay")) == (10, 36, 20)
    assert (there(went(loop, 1).economy, "plank"), there(loop.economy, "log"), there(loop.economy, "clay")) == (10, 30, 21)


def test_a_card_that_stands_still_leaves_its_part_of_an_empty_store_to_the_others() -> None:
    cards = (line("saw", {"plank": 1}, {"log": 1}), line("hew", {"beam": 1}, {"log": 1}))
    made = small(lowered("plank"), used(1, "plank"), fall(4, "log"), cards=cards)
    loop = begun(holding(plank=30, log=0), made, hands={"saw": 9, "hew": 9})
    assert loop.now().table.hands == {CardId("hew"): 4}
    assert (there(went(loop, 5).economy, "plank"), there(loop.economy, "beam"), there(loop.economy, "log")) == (25, 20, 0)


def test_hands_on_it_that_take_nothing_all_make_waste() -> None:
    loop = begun(holding(stone=30), small(lowered(), used(1), cards=(line("dig", {"stone": 1}),)), hands={"dig": 3})
    assert loop.now().table.wasted == {CardId("dig"): 3}
    assert there(went(loop, 5).economy, "stone") == 25


def test_what_only_comes_with_the_first_thing_made_is_lost_and_stops_nobody() -> None:
    cut: Card = line("cut", {"wood": 2, "bark": 1}, {"edge": 1})
    loop = went(begun(holding(wood=0, bark=30, edge=36), small(lowered("bark"), used(1, "bark"), cards=(cut,)), hands={"cut": 1}), 4)
    assert (there(loop.economy, "wood"), there(loop.economy, "bark"), there(loop.economy, "edge")) == (8, 26, 28)


BUSY = small(lowered(), lowered("plank", Fraction(31, 3)), fall(Fraction(5, 7)), used(Fraction(13, 11)), used(Fraction(17, 13), "plank", "nails"),
             cards=(line("saw", {"plank": 2}, {"stone": Fraction(1, 3)}), line("dig", {"stone": Fraction(4, 9)}), waiting("wall", 9)))


class Looked(Played):
    """Counts the instants it looks at."""

    looks = 0

    def now(self) -> Instant:
        self.looks += 1
        return super().now()


def busy(stops: list[int]) -> tuple[Economy, int]:
    economy, looks = holding(stone=14, plank=13), 0
    hands = begun(economy, BUSY, hands={"saw": 1, "dig": 1}).asks
    for stop in stops:
        loop = Looked(economy, BUSY, OPEN, hands)
        economy, looks = through(loop, stop).economy, looks + loop.looks
    return economy, looks


def first_at_its_cap(store: str, top: Fraction) -> int:
    lo, hi = 0, 40 * HOUR
    while hi - lo > 1:
        mid = (lo + hi) // 2
        lo, hi = (mid, hi) if there(busy([mid])[0], store) > top else (lo, mid)
    return hi


def test_it_comes_down_to_its_cap_in_few_steps_wherever_the_span_is_cut() -> None:
    end = 40 * HOUR
    whole, looks = busy([end])
    downs = [first_at_its_cap("stone", Fraction(10)), first_at_its_cap("plank", Fraction(31, 3))]
    assert all(HOUR < down < end for down in downs) and looks < 25
    for cuts in (downs, [d - 1 for d in downs], [d + 1 for d in downs], [7 * n * 997 for n in range(1, 20)]):
        assert busy([*sorted(cuts), end])[0] == whole


def in_the_cellar(made: Catalogue, *names: str) -> Catalogue:
    return replace(made, effects={EffectId(n): replace(made.effects[EffectId(n)], when=ALWAYS) for n in names}, cards={}, people={},
                   questions={})


@pytest.mark.parametrize(("store", "whole", "part"), [("meat", "i-4/r_cellar_meat", "ii-6/r_dug_cellar"),
                                                      ("roots", "i-4/r_cellar_roots", "ii-6/r_dug_cellar_roots")])
def test_on_the_real_sheets_a_dug_store_takes_a_third_off_the_cellars_room_alone(made: Catalogue, store: str, whole: str, part: str) -> None:
    amount = made.effects[EffectId(whole)].amount
    assert isinstance(amount, Fraction)
    tops: Mapping[int, int] = {n: cap(begun(holding(), in_the_cellar(made, *names)).now().town, StoreId(store))
                               for n, names in enumerate(((), (whole,), (whole, part)))}
    assert tops == {0: units(36), 1: units(1) * (36 + amount), 2: units(1) * (36 + amount * Fraction(2, 3))}


def test_on_the_real_sheets_what_the_smaller_cellar_cant_hold_is_used_first(made: Catalogue) -> None:
    real = in_the_cellar(made, "i-4/r_cellar_meat", "ii-6/r_dug_cellar")
    town = replace(real, effects={**real.effects, **{e.id: e for e in (fall(3, "meat"), used(2, "meat"))}})
    loop = went(begun(holding(meat=84), town), 5)
    assert there(loop.economy, "meat") == 74
    assert there(went(loop, 20).economy, "meat") == 68
