"""What a visit asks of the economy, applied in order (EN21, EN35)."""
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.conditions import ALWAYS, Fact
from ashfall_app.design.effects import Do, On, Per
from ashfall_app.design.records import Move
from ashfall_app.economy.changes import show
from ashfall_app.economy.state import CardState
from ashfall_app.economy.steps import Change, RaidsTold, Reopen, Step, apply, begin
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from tests.economy.small import DAY, OPEN, card, rate, small, there
from tests.economy.towns import facts_of, holding

STONE = StoreId("stone")


def move(amount: int, takes: bool = False, part: bool = False) -> Move:
    return Move(ALWAYS, STONE, Fraction(amount), takes, part)


def applied(*changes: Change, stone: int, wall: int = 0) -> Step:
    """On a store that holds 36, with a build that wants so many, when it wants any."""
    made = small(cards=(card("wall", {"stone": wall}),) if wall else (), counts=("ash_some",))
    return apply(holding(7, stone=stone), made, facts_of(made, OPEN), changes)


def test_a_take_stops_at_what_is_there_and_says_what_went() -> None:
    step = applied(rate("cost", On.STORE, "stone", 9, Per.ONCE, Do.TAKE), stone=5)
    assert (there(step.economy, "stone"), step.moved) == (0, {STONE: -units(5)})


def test_changes_go_in_order() -> None:
    gift, cost = rate("gift", On.YIELD, "stone", 4, Per.ONCE), move(6, takes=True)
    assert applied(gift, cost, stone=3).moved == {STONE: -units(2)}
    assert applied(cost, gift, stone=3).moved == {STONE: units(1)}
    assert there(applied(cost, move(1, takes=True, part=True), gift, stone=30).economy, "stone") == 4


def test_a_gift_fills_the_store_then_the_piles_and_the_rest_goes_past_the_room() -> None:
    some, lots = applied(move(20), stone=30, wall=10), applied(move(50), stone=30, wall=10)
    wall = CardId("wall")
    assert (there(some.economy, "stone"), some.economy.cards[wall].pile, some.moved) == (40, {STONE: units(10)}, {STONE: units(20)})
    assert some.piled == lots.piled == {STONE: units(10)} and applied(move(6), stone=30, wall=10).piled == {}
    assert (there(lots.economy, "stone"), lots.economy.cards[wall].pile, lots.moved) == (70, {STONE: units(10)}, {STONE: units(50)})


def test_two_piles_have_equal_parts_of_a_gift() -> None:
    made = small(cards=(card("wall", {"stone": 20}), card("gate", {"stone": 20})))
    cards = apply(holding(stone=36), made, facts_of(made, OPEN), (move(10),)).economy.cards
    assert [cards[CardId(name)].pile for name in ("wall", "gate")] == [{STONE: units(5)}] * 2


def test_the_page_and_a_card_done_again_are_kept() -> None:
    made = small(cards=(card("wall"),))
    begun = begin(made, DAY)
    raided = replace(begun, time=9, raids=replace(begun.raids, untold=((made.cards[CardId("wall")].place, None, 1),)),
                     cards={CardId("wall"): CardState(stage=1, turns=1)})
    step = apply(raided, made, facts_of(made, OPEN), (Reopen(CardId("wall")), RaidsTold(len(raided.raids.untold))))
    assert step.economy.cards == {CardId("wall"): CardState(turns=2)} and not step.economy.raids.untold
    assert (Fact.STAGE, "wall") in step.changed
    shown = show(step.economy, (CardId("wall"),))
    assert shown.cards == {CardId("wall"): CardState(turns=2, first_shown=9)}
    assert show(replace(shown, time=20), (CardId("wall"),)).cards == shown.cards
