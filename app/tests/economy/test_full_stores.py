"""EN35 and EN55: what a full store does with what still comes in."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Name, Op, Value
from ashfall_app.design.effects import Do, On, Per
from ashfall_app.design.parts.kept import Holder
from ashfall_app.economy.state import CardState, Economy
from ashfall_app.economy.stores import OPENS_WITH
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import units
from tests.economy.small import OPEN, begun, card, line, question, rate, small, there, went
from tests.economy.test_split_spans import FACTS
from tests.economy.towns import holding

FOUND: dict[Name, Value] = {**FACTS, (Fact.SEEN, "K1"): True, (Fact.SEEN, "K2"): True}


def pile(economy: Economy, name: str, store: str = "stone") -> Fraction:
    return Fraction(economy.cards.get(CardId(name), CardState()).pile.get(StoreId(store), 0), units(1))


def waiting(name: str, stone: int) -> Card:
    """A build whose stage needs something that hasn't happened, so that its pile stays beside it (EN20)."""
    return replace(card(name, {"stone": stone}), needs={1: Atom(Fact.SEEN, "later")})


def test_the_piles_of_open_builds_come_to_more_than_the_cap_and_the_store_keeps_its_own() -> None:
    made = small(rate("fall", On.STORE, "stone", 2), cards=(waiting("wall", 60), waiting("gate", 40)))
    loop = went(begun(holding(stone=60), made), 100)
    assert (pile(loop.economy, "wall"), pile(loop.economy, "gate"), there(loop.economy, "stone")) == (60, 40, 60)


@pytest.mark.parametrize(("laid", "gets"), [(None, (0, 1, 0)), (Fraction(239, 4), (0, Fraction(1, 4), Fraction(3, 4)))], ids=["all", "rest"])
def test_a_piece_goes_to_the_first_started_build_and_the_next_gets_what_it_leaves(laid: Fraction | None, gets: tuple[Fraction, ...]) -> None:
    """863: one hand-hour digs one stone, and `laid` is what already lies in the first started pile. The first build isn't started."""
    made = small(cards=(line("dig", {"stone": 1}), waiting("gate", 40), waiting("wall", 60), waiting("well", 50)))
    pile_ = {} if laid is None else {StoreId("stone"): int(laid * units(1))}
    cards = {CardId("wall"): CardState(tapped=True, pile=pile_), CardId("well"): CardState(tapped=True)}
    loop = went(begun(replace(holding(stone=60), cards=cards), made, hands={"dig": 1}), 1)
    assert tuple(pile(loop.economy, b) for b in ("gate", "wall", "well")) == (gets[0], (laid or 0) + gets[1], gets[2])


def test_the_largest_cost_asked_is_read_again_once_a_count_opens_a_build_and_a_question() -> None:
    """A question's answer may take one store in two parts."""
    some = Atom(Fact.STATE, "ash_some", Op.IS_NOT, "False")
    cost = (Case(ALWAYS, (rate("one", On.STORE, "wood", 30, op=Do.TAKE), rate("two", On.STORE, "wood", 25, op=Do.TAKE))),)
    asks = question("q")
    asks = replace(asks, answers=(replace(asks.answers[0], cost=cost), asks.answers[1]))
    made = small(cards=(replace(card("wall", {"stone": 60}), when=some), card("gate", {"stone": 40})), counts=("ash_some",), questions=(asks,))
    for ash, stone in ((0, 40), (1, 60)):
        for is_open, wood in ((False, 36), (True, 55)):
            loop = begun(holding(pale_ash=ash, stone=0, wood=0), made, {**OPEN, (Fact.OPEN, "q"): is_open})
            assert {s: loop.now().caps[StoreId(s)] for s in ("stone", "wood")} == {"stone": units(stone), "wood": units(wood)}


def test_a_pile_under_work_is_no_part_of_what_the_cap_counts() -> None:
    made = small(rate("fall", On.STORE, "stone", 2), cards=(replace(card("wall", {"stone": 60}), work_hh=(Case(ALWAYS, Fraction(9)),)),))
    under_way = CardState(pile={StoreId("stone"): units(60)}, work=Segment(0, 0, 0))
    loop = went(begun(replace(holding(stone=30), cards={CardId("wall"): under_way}), made), 10)
    assert (pile(loop.economy, "wall"), there(loop.economy, "stone")) == (60, 36)


@pytest.mark.parametrize(("facts", "holds"), [
    ({(Fact.OPEN, "o_ask"): True}, 60), ({}, 36),
    ({(Fact.STATE, "o_ask"): "yes", (Fact.SEEN, "free"): True}, 50), ({(Fact.STATE, "o_ask"): "yes"}, 36)], ids=["open", "shut", "can change", "settled"])
def test_a_store_has_room_for_an_answer_only_while_it_can_be_given(facts: dict[Name, Value], holds: int) -> None:
    """100 stone falls in. The cap is never less than the largest single cost asked of the store while it is open, and a change of
    the answer given is asked while `until` holds: of 50, and never of 70, whose `when` doesn't hold."""
    of = {n: replace(question("o_ask").answers[0], cost=(Case(ALWAYS, (rate(f"price{n}", On.NEED, "stone", n, Per.ONCE),)),)) for n in (40, 50, 60, 70)}
    asks = replace(question("o_ask"), answers=(of[40], of[60]), changes=(of[50], replace(of[70], when=Atom(Fact.SEEN, "later"))), until=Atom(Fact.SEEN, "free"))
    made = small(rate("fall", On.STORE, "stone", 2), questions=(asks,))
    loop = went(begun(holding(stone=30), made, {**OPEN, (Fact.OPEN, "o_ask"): False, **facts}), 50)
    assert there(loop.economy, "stone") == holds


def test_on_the_real_sheets_open_builds_share_what_a_full_store_cant_hold(made: Catalogue) -> None:
    """100 stones come in. The largest cost asked is the cap, and the smallest pile fills first. No stage
    starts, so that every pile stays beside its build."""
    later = {name: replace(c, needs={n: Atom(Fact.SEEN, "later") for n in range(1, (c.stages or 1) + 1)}) for name, c in made.cards.items()}
    loop = went(begun(holding(stones=60, heap=0), replace(made, cards=later), FOUND, {"stream_bed": 2}), 5)
    assert there(loop.economy, "stones") == 72
    assert [pile(loop.economy, name, "stones") for name in ("rack_roof", "clay_hearth", "larder_floor")] == [24, 30, 34]


def test_a_full_store_loses_only_the_spare_and_says_how_many_hands_make_it() -> None:
    made = small(rate("used", On.NEED, "stone", 1), cards=(line("dig", {"stone": 1}),))
    loop = went(begun(holding(stone=36), made, hands={"dig": 3}), 10)
    assert there(loop.economy, "stone") == 36
    assert loop.now().table.wasted == {CardId("dig"): 2}


def test_a_card_that_takes_something_slows_to_what_is_used_and_wastes_nothing() -> None:
    made = small(rate("used", On.NEED, "plank", 1), cards=(line("saw", {"plank": 2}, {"log": 3}),))
    loop = went(begun(holding(plank=36, log=36), made, hands={"saw": 4}), 10)
    assert (there(loop.economy, "plank"), there(loop.economy, "log")) == (36, 6)
    assert loop.now().table.wasted == {}


def test_on_the_real_sheets_a_full_pot_cooks_what_is_eaten(made: Catalogue) -> None:
    loop = begun(holding(meals=36, roots=30, meat=30), made, FACTS, {"cook_pot": 9})
    eaten = -sum(x.gets for x in loop.now().table.lines if x.store == "meals" and x.gets < 0)
    pot = made.cards[CardId("cook_pot")].standing
    assert pot is not None and eaten > 0
    went(loop, 2)
    assert there(loop.economy, "meals") == 36
    assert there(loop.economy, "roots") == 30 - 2 * eaten * dict(pot.takes)[StoreId("roots")]
    assert CardId("cook_pot") not in loop.now().table.wasted


def test_on_the_real_sheets_hands_on_a_full_store_are_counted(made: Catalogue) -> None:
    """Once every pile is full too."""
    loop = went(begun(holding(stones=36, heap=0), made, FOUND, {"stream_bed": 2}), 10)
    assert loop.now().table.wasted == {CardId("stream_bed"): 2}


def test_the_cellars_room_comes_on_top_of_the_stores_own() -> None:
    held = replace(rate("cellar", On.CAP, "roots", 48, Per.STANDING), held_in=Holder.CELLAR)
    made = small(held, rate("fall", On.STORE, "roots", 2), rate("drop", On.STORE, "stone", 2))
    loop = went(begun(holding(), made), 100)
    assert (there(loop.economy, "roots"), there(loop.economy, "stone")) == (OPENS_WITH + 48, OPENS_WITH)
