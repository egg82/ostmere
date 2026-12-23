"""EN55, EN57 and answer 321: hands and stores that feed back on each other."""
from collections.abc import Mapping
from fractions import Fraction

from ashfall_app.design.effects import On
from ashfall_app.design.ids import ConsumerId, PersonId
from ashfall_app.economy.settling.balance import table
from ashfall_app.economy.shares import Held, Table, Use, Worker
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from tests.economy.small import begun, line, rate, small
from tests.economy.towns import holding

EMPTY, FULL = Held(short=True), Held(full=True)
type Numbers = Mapping[str, int]


def works(name: str, makes: Numbers, takes: Numbers | None = None) -> Use:
    made, taken = (tuple((StoreId(s), Fraction(n)) for s, n in of.items()) for of in (makes, takes or {}))
    return Use(CardId(name), taken, made, True)


def somebody(*plans: Mapping[str, Fraction]) -> tuple[Worker, ...]:
    return (Worker(((PersonId("ann"), Fraction(1)),), tuple({CardId(c): n for c, n in plan.items()} for plan in plans)),)


def halves(*cards: str) -> tuple[Worker, ...]:
    return somebody({card: Fraction(1, len(cards)) for card in cards})


def held(**stores: Held) -> dict[StoreId, Held]:
    return {StoreId(s): how for s, how in stores.items()}


BURN, SMELT = works("burn", {"charcoal": 5}), works("smelt", {"iron": 3}, {"charcoal": 6})


def balanced(found: Table, store: str) -> bool:
    return found.rates[StoreId(store)] == 0


def test_a_hand_that_uses_more_than_a_hand_makes_works_as_much_as_is_made() -> None:
    found = table((BURN, SMELT), halves("burn", "smelt"), held(charcoal=EMPTY))
    assert found.hands == {"burn": Fraction(6, 11), "smelt": Fraction(5, 11)} and balanced(found, "charcoal")
    assert found.each == {"ann": found.hands}


def test_the_same_two_at_a_full_store() -> None:
    """Burning takes wood here, so it makes only what is used, and what it leaves goes to the smelting that uses more."""
    burn = works("burn", {"charcoal": 5}, {"wood": 4})
    found = table((burn, SMELT), somebody({"burn": Fraction(9, 10), "smelt": Fraction(1, 10)}), held(charcoal=FULL))
    assert found.hands == {"burn": Fraction(6, 11), "smelt": Fraction(5, 11)} and balanced(found, "charcoal")


def test_a_ring_of_three_that_waits_on_itself_stands_still() -> None:
    """Each makes twice what the next takes, and there is nothing to begin with."""
    ring = tuple(works(f"c{n}", {f"s{n}": 2}, {f"s{(n + 1) % 3}": 1}) for n in range(3))
    dry = held(s0=EMPTY, s1=EMPTY, s2=EMPTY)
    assert table(ring, halves("c0", "c1", "c2", "walls"), dry).hands == {"walls": 1}


def test_a_ring_of_three_that_is_fed_settles_exactly() -> None:
    ring = tuple(works(f"c{n}", {f"s{n}": 1}, {f"s{(n + 1) % 3}": 2}) for n in range(3))
    drip = Use(ConsumerId("drip"), (), ((StoreId("s0"), Fraction(1)),))
    found = table((*ring, drip), halves("c0", "c1", "c2", "walls"), held(s0=EMPTY, s1=EMPTY, s2=EMPTY))
    assert found.hands == {"c0": Fraction(1, 11), "c1": Fraction(2, 11), "c2": Fraction(4, 11), "walls": Fraction(4, 11)}
    assert balanced(found, "s1") and balanced(found, "s2") and found.rates[StoreId("s0")] == Fraction(4, 11)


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
