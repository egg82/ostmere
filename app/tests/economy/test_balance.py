"""EN55, EN57 and answers 321, 323 and 359: what the stores leave the hands, and where the hands go that they free."""
import random
from collections.abc import Callable, Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.effects import On
from ashfall_app.design.ids import ConsumerId, PersonId
from ashfall_app.economy.loop import Asks, Loop, after, events
from ashfall_app.economy.settling.balance import table
from ashfall_app.economy.shares import Held, Table, Use, Worker
from ashfall_app.economy.state import Economy
from ashfall_app.economy.stores import Town
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from tests.economy.small import HOUR, OPEN, begun, line, rate, small, there, through, went
from tests.economy.towns import facts_of, holding

EMPTY, FULL = Held(short=True), Held(full=True, eases=True)
type Numbers = Mapping[str, int]


def works(name: str, makes: Numbers, takes: Numbers | None = None) -> Use:
    made, taken = (tuple((StoreId(s), Fraction(n)) for s, n in of.items()) for of in (makes, takes or {}))
    return Use(CardId(name), taken, made, True)


def somebody(*plans: Mapping[str, Fraction]) -> tuple[Worker, ...]:
    return (Worker(((PersonId("ann"), Fraction(1)),), tuple({CardId(c): n for c, n in plan.items()} for plan in plans)),)


def halves(*cards: str) -> tuple[Worker, ...]:
    return somebody({card: Fraction(1, len(cards)) for card in cards})


def hands_on(*cards: str) -> tuple[Worker, ...]:
    """Somebody on each, who does nothing else."""
    return tuple(Worker(((PersonId(f"on_{c}"), Fraction(1)),), ({CardId(c): Fraction(1)},)) for c in cards)


def held(**stores: Held) -> dict[StoreId, Held]:
    return {StoreId(s): how for s, how in stores.items()}


BURN, SMELT = works("burn", {"charcoal": 5}), works("smelt", {"iron": 3}, {"charcoal": 6})


def balanced(found: Table, store: str) -> bool:
    return found.rates[StoreId(store)] == 0


def comes(store: str, amount: int) -> Use:
    return Use(ConsumerId(f"{store}_comes"), (), ((StoreId(store), Fraction(amount)),))


def test_a_card_alone_works_as_much_as_its_input_comes_in() -> None:
    pot = works("pot", {"meals": 1}, {"roots": 2})
    found = table((pot, comes("roots", 1)), halves("pot"), held(roots=EMPTY))
    assert found.hands == {"pot": Fraction(1, 2)} and found.each == {"ann": found.hands} and balanced(found, "roots")


def test_a_card_alone_at_a_full_store_makes_what_is_used() -> None:
    pot, eaten = works("pot", {"meals": 4}, {"roots": 2}), Use(ConsumerId("mouths"), ((StoreId("meals"), Fraction(1)),))
    found = table((pot, eaten), halves("pot"), held(meals=FULL))
    assert found.hands == {"pot": Fraction(1, 4)} and found.each == {"ann": found.hands} and balanced(found, "meals")


def test_a_freed_hand_that_goes_to_the_supplier_leaves_the_held_card_at_its_pace() -> None:
    """Half a hand burns two and a half, and the smelting that they feed takes 5/12 of a hand. The twelfth it leaves goes to the
    burning, and what that adds stays in the store."""
    found = table((BURN, SMELT), halves("burn", "smelt"), held(charcoal=EMPTY))
    assert found.hands == {"burn": Fraction(7, 12), "smelt": Fraction(5, 12)}
    assert found.each == {"ann": found.hands} and found.rates[StoreId("charcoal")] == Fraction(5, 12)


def test_at_a_full_store_one_that_goes_to_the_use_of_it_leaves_the_maker_at_its_pace() -> None:
    burn = works("burn", {"charcoal": 5}, {"wood": 4})
    found = table((burn, SMELT), somebody({"burn": Fraction(9, 10), "smelt": Fraction(1, 10)}), held(charcoal=FULL))
    assert found.hands == {"burn": Fraction(3, 25), "smelt": Fraction(22, 25)}


def test_a_handing_on_that_empties_another_store_slows_its_cards_and_what_they_leave_is_idle() -> None:
    """The pot has no roots. The smelting that gets its half as well could use six, and four come in."""
    pot = works("pot", {"meals": 1}, {"roots": 2})
    found = table((pot, SMELT, comes("charcoal", 4)), somebody({"pot": Fraction(1, 2), "smelt": Fraction(1, 2)}, {"dig": Fraction(1)}),
                  held(roots=EMPTY, charcoal=EMPTY))
    assert found.hands == {"smelt": Fraction(2, 3)} and found.each == {"ann": found.hands} and balanced(found, "charcoal")


def test_a_mix_that_is_all_held_back_hands_on_to_the_towns_cards_that_nothing_holds() -> None:
    """Nobody is on the frying yet, and it would wait for the same roots."""
    pot, fry = works("pot", {"meals": 1}, {"roots": 2}), works("fry", {"meals": 1}, {"roots": 1})
    own, town = {"pot": Fraction(1)}, {c: Fraction(1, 4) for c in ("pot", "fry", "dig", "cut")}
    assert table((pot, fry), somebody(own, town), held(roots=EMPTY)).hands == {"dig": Fraction(1, 2), "cut": Fraction(1, 2)}


def test_a_mix_that_is_all_held_back_with_nothing_after_it_is_idle() -> None:
    pot = works("pot", {"meals": 1}, {"roots": 2})
    assert table((pot,), halves("pot"), held(roots=EMPTY)).each == {"ann": {}}


def test_a_part_that_waits_for_something_else_goes_to_the_others() -> None:
    """No meat comes in, so the pot leaves all its roots to the frying."""
    pot, fry = works("pot", {"meals": 1}, {"roots": 1, "meat": 1}), works("fry", {"meals": 1}, {"roots": 2})
    found = table((pot, fry, comes("roots", 1)), halves("pot", "fry"), held(roots=EMPTY, meat=EMPTY))
    assert found.hands == {"fry": Fraction(1, 2)}


def test_two_that_hold_each_other_at_two_empty_stores_leave_the_rest() -> None:
    """Equal parts are one of each. Either one could use more of what the other leaves only by taking from what holds the other."""
    a, b = works("a", {}, {"s": 1, "t": 3}), works("b", {}, {"s": 3, "t": 1})
    found = table((a, b, comes("s", 2), comes("t", 2)), hands_on("a", "b"), held(s=EMPTY, t=EMPTY))
    assert found.hands == {"a": Fraction(1, 3), "b": Fraction(1, 3)}
    assert found.rates[StoreId("s")] == found.rates[StoreId("t")] == Fraction(2, 3)


def test_a_ring_of_three_that_waits_on_itself_stands_still() -> None:
    """Each makes twice what the next takes, and there is nothing to begin with."""
    ring = tuple(works(f"c{n}", {f"s{n}": 2}, {f"s{(n + 1) % 3}": 1}) for n in range(3))
    dry = held(s0=EMPTY, s1=EMPTY, s2=EMPTY)
    assert table(ring, halves("c0", "c1", "c2", "walls"), dry).hands == {"walls": 1}


def test_a_ring_of_three_that_is_fed_settles_exactly() -> None:
    ring = tuple(works(f"c{n}", {f"s{n}": 1}, {f"s{(n + 1) % 3}": 2}) for n in range(3))
    found = table((*ring, comes("s0", 1)), hands_on("c0", "c1", "c2"), held(s0=EMPTY, s1=EMPTY, s2=EMPTY))
    assert found.hands == {"c0": Fraction(1, 7), "c1": Fraction(2, 7), "c2": Fraction(4, 7)}
    assert all(balanced(found, f"s{n}") for n in range(3))


def test_an_empty_store_feeds_a_card_and_a_fire_alike_and_the_hands_left_over_go_to_the_mix() -> None:
    """Four come in. The fire can use one of its part, so the lamps and the pot have one and a half each."""
    uses = (Use(ConsumerId("logs"), (), ((StoreId("oil"), Fraction(4)),)), Use(ConsumerId("fire"), ((StoreId("oil"), Fraction(1)),)),
            Use(ConsumerId("lamps"), ((StoreId("oil"), Fraction(3)),)), works("pot", {"meals": 1}, {"oil": 6}))
    found = table(uses, halves("pot", "dig"), held(oil=EMPTY))
    assert found.hands == {"pot": Fraction(1, 4), "dig": Fraction(3, 4)}
    assert {x.source: -x.gets for x in found.lines if x.want < 0} == {"fire": 1, "lamps": Fraction(3, 2), "pot": Fraction(3, 2)}


def test_what_one_plan_cant_use_goes_to_the_next_and_idle_time_stays_idle() -> None:
    dry = works("pot", {"meals": 1}, {"roots": 2})
    found = table((dry,), somebody({"pot": Fraction(1, 2)}, {"dig": Fraction(1)}), held(roots=EMPTY))
    assert found.hands == {"dig": Fraction(1, 2)}


def test_in_the_loop_a_dry_card_lets_go_and_starts_again_with_the_rest() -> None:
    """Nothing comes in, so the pot stops. Its pause still waits for an hour of the whole draw."""
    made = small(rate("lamps", On.NEED, "roots", 1), cards=(line("pot", {"meals": 1}, {"roots": 2}), line("dig", {"stone": 1})))
    loop = begun(holding(roots=0), made, hands={"pot": 1, "dig": 1})
    at = loop.now()
    assert at.table.hands == {"dig": 1}
    assert {p.resume_at for p in loop.economy.pauses} == {units(3)}


def mixed(*workers: Worker) -> Callable[[Town], tuple[Worker, ...]]:
    return lambda _: workers


def moves(made: Catalogue, economy: Economy, *workers: Worker) -> Loop:
    return Loop(economy, made, facts_of(made, OPEN), Asks(mixed(*workers)))


STEEL = small(cards=(line("burn", {"charcoal": 5}), line("smelt", {"iron": 3}, {"charcoal": 2})))
POTS = small(rate("eaten", On.NEED, "meals", 1), cards=(line("pot", {"meals": 5}, {"roots": 1}), line("feast", {"joy": 1}, {"meals": 2})))


def test_a_held_card_goes_back_to_its_whole_draw_when_an_hour_of_it_is_there() -> None:
    """Three an hour is its whole draw, and 5/12 of one gathers in an hour, so that takes 7.2 hours."""
    loop = moves(STEEL, holding(charcoal=0), *halves("burn", "smelt"))
    went(loop, 7)
    assert loop.now().table.hands == {"burn": Fraction(7, 12), "smelt": Fraction(5, 12)} and 2 < there(loop.economy, "charcoal") < 3
    went(loop, Fraction(21, 100))
    assert loop.now().table.hands == {"burn": Fraction(1, 2), "smelt": Fraction(1, 2)} and not loop.economy.pauses


def test_a_gift_on_the_way_there_is_used_when_nothing_else_comes_in() -> None:
    made = small(cards=(line("smelt", {"iron": 3}, {"charcoal": 2}),))
    loop = moves(made, holding(charcoal=0), *halves("smelt"))
    loop.now()
    loop.economy = replace(loop.economy, stores=holding(charcoal=3).stores)
    assert loop.now().table.hands == {"smelt": 1}
    assert there(went(loop, 1).economy, "iron") == Fraction(3, 2)


def test_what_is_left_on_the_way_there_is_used_once_nobody_brings_more() -> None:
    loop = went(moves(STEEL, holding(charcoal=0), *halves("burn", "smelt")), 5)
    assert 2 < there(loop.economy, "charcoal") < 3 and loop.economy.parted
    loop = moves(STEEL, loop.economy, *halves("smelt"))
    assert loop.now().table.hands == {"smelt": 1} and there(went(loop, 1).economy, "charcoal") == 0


def feast() -> Loop:
    """The meals are full. The pot makes the one that is eaten and what it leaves goes to the feast, which eats more."""
    return moves(POTS, holding(meals=36, roots=36), Worker(((PersonId("ann"), Fraction(1)),), ({CardId("pot"): Fraction(1)}, {CardId("feast"): Fraction(1)})))


def test_a_held_maker_keeps_its_pace_until_an_hours_use_has_gone_from_the_full_store() -> None:
    """It would else start with the first drop that goes, and be stopped by the next."""
    loop = feast()
    first = loop.now().table.hands
    assert first == {"pot": Fraction(1, 5), "feast": Fraction(4, 5)}
    went(loop, Fraction(1, 2))
    assert loop.now().table.hands == first and there(loop.economy, "meals") < 36
    went(loop, Fraction(3, 2))
    assert loop.now().table.hands == {"pot": 1}


@pytest.mark.parametrize("cut", range(3))
def test_cut_anywhere_they_end_the_same(cut: int) -> None:
    end = 60 * HOUR
    for begins in (lambda: moves(STEEL, holding(charcoal=0), *halves("burn", "smelt")), feast):
        whole, loop = through(begins(), end).economy, begins()
        for stop in (*sorted(random.Random(cut).sample(range(1, end), 30)), end):
            loop = Loop(through(loop, stop).economy, loop.plan.catalogue, facts_of(loop.plan.catalogue, OPEN), loop.asks)
        assert loop.economy == whole


def test_they_stay_as_they_are_for_an_hour_or_so() -> None:
    """No town goes to and fro between two answers in ever shorter steps."""
    for loop in (moves(STEEL, holding(charcoal=0), *halves("burn", "smelt")), feast()):
        at = set[int]()
        while loop.economy.time < 60 * HOUR:
            at.add(loop.economy.time)
            loop.economy = after(loop.now(), min([60 * HOUR, *events(loop.now())]))
        assert len(at) < 60
