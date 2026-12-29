"""Stores whose cards keep to their parts though it has moved off empty or off full (answers 359 and 367)."""
from collections.abc import Callable
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Op
from ashfall_app.design.effects import Do, On, Per
from ashfall_app.design.ids import PLAYER, PersonId
from ashfall_app.economy.loop import Asks
from ashfall_app.economy.shares import Worker
from ashfall_app.economy.state import CardShare, CardState, Day, Economy, Mix
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from tests.economy.small import HOUR, OPEN, Played, card, line, pinned, rate, small, there, through, went
from tests.economy.towns import holding

END = 30 * HOUR
SEEN = (Fact.SEEN, "stopped")
STOPPED = Atom(*SEEN, Op.TRUE)


def retired(made: Card) -> Card:
    assert made.standing
    return replace(made, standing=replace(made.standing, retired_by=STOPPED))


BURN, SMELT = line("burn", {"charcoal": 5}), retired(line("smelt", {"iron": 3}, {"charcoal": 2}))
STEEL = small(cards=(BURN, SMELT))
POTS = small(rate("eaten", On.NEED, "meals", 1), cards=(retired(line("pot", {"meals": 5}, {"roots": 1})), line("feast", {"joy": 1}, {"meals": 2})))


def play(made: Catalogue, economy: Economy, *cards: str, stopped: bool = False) -> Played:
    """One pair of hands, with equal parts on each of the cards."""
    worker = Worker(((PersonId("ann"), Fraction(1)),), ({CardId(c): Fraction(1, len(cards)) for c in cards},))
    return Played(economy, made, {**OPEN, SEEN: stopped}, Asks(lambda _: (worker,)))


def dry() -> Played:
    return play(STEEL, holding(charcoal=0), "burn", "smelt")


def brimful() -> Played:
    return play(POTS, holding(meals=36, roots=30), "pot", "feast")


TOWNS = pytest.mark.parametrize(("begins", "store", "hours"), [(dry, "charcoal", 5), (brimful, "meals", Fraction(1, 2))])


@TOWNS
def test_a_save_made_while_a_store_is_parted_goes_on_as_if_never_cut(begins: Callable[[], Played], store: str, hours: Fraction) -> None:
    whole = through(begins(), END).economy
    for minutes in (-20, -7, 0, 9):
        cut = went(begins(), hours + Fraction(minutes, 60))
        assert cut.economy.parted == {store}
        assert through(Played(cut.economy, cut.plan.catalogue, OPEN, cut.asks), END).economy == whole


@TOWNS
def test_a_store_is_parted_no_longer_once_what_drew_on_it_has_no_hands(begins: Callable[[], Played], store: str, hours: Fraction) -> None:
    loop = went(begins(), hours)
    assert loop.economy.parted == {store}
    other = Played(loop.economy, small(cards=(BURN, line("dig", {"stone": 1}))), OPEN, Asks(lambda _: pinned({"dig": 1})))
    other.now()
    assert other.economy.parted == set() and not other.economy.pauses


@TOWNS
def test_a_store_is_parted_no_longer_once_what_it_held_is_retired(begins: Callable[[], Played], store: str, hours: Fraction) -> None:
    loop = went(begins(), hours)
    after = Played(loop.economy, loop.plan.catalogue, {**OPEN, SEEN: True}, loop.asks)
    after.now()
    assert loop.economy.parted == {store} and store not in after.economy.parted


def test_a_store_smaller_than_an_hours_draw_starts_its_cards_again_when_it_is_full() -> None:
    """Answer 367a. The card asks two an hour of a store that holds one."""
    made = small(rate("fits", On.CAP, "charcoal", 1, Per.STANDING, Do.SET), rate("comes", On.STORE, "charcoal", 1), cards=(SMELT,))
    loop = play(made, holding(charcoal=0), "smelt")
    loop.now()
    assert {p.resume_at for p in loop.economy.pauses} == {loop.now().caps[StoreId("charcoal")]}
    gathers = replace(holding(charcoal=1), parted=loop.economy.parted, pauses=loop.economy.pauses)
    again = play(made, gathers, "smelt")
    assert again.now().table.hands == {"smelt": 1} and not again.economy.pauses


def test_a_full_store_smaller_than_an_hours_use_lets_its_maker_go_too() -> None:
    """Answer 367a. The hands that the pot can't use go to a feast that eats more than the store holds in an hour."""
    made = small(rate("fits", On.CAP, "meals", 1, Per.STANDING, Do.SET), *POTS.effects.values(), cards=tuple(POTS.cards.values()))
    ann = Worker(((PersonId("ann"), Fraction(1)),), ({CardId("pot"): Fraction(1)}, {CardId("feast"): Fraction(1)}))
    loop = Played(holding(meals=1, roots=30), made, OPEN, Asks(lambda _: (ann,)))
    assert loop.now().table.hands[CardId("pot")] == Fraction(1, 5)
    assert went(loop, Fraction(1, 2)).economy.parted == {"meals"}
    assert went(loop, Fraction(1, 4)).now().table.hands == {"pot": 1}


def left_over(rest: int) -> Played:
    """The burning has run out of logs, so what it left of the charcoal waits for more."""
    made = small(cards=(line("burn", {"charcoal": 5}, {"logs": 1}), SMELT,
                        replace(card("tongs"), inputs=(Case(ALWAYS, {StoreId("charcoal"): Fraction(1)}),), stages=1)))
    loop = play(made, holding(charcoal=0, logs=0), "burn", "smelt")
    loop.now()
    loop.economy = replace(loop.economy, stores=holding(charcoal=rest, logs=0).stores, parted=frozenset({StoreId("charcoal")}),
                           cards={**loop.economy.cards, CardId("tongs"): CardState(tapped=True)})
    return loop


def test_a_stage_that_needs_no_more_than_what_is_left_takes_it() -> None:
    """Answer 367b. The smelting asks two an hour and gets none of the one that is left."""
    loop = left_over(1)
    assert loop.now().table.hands == {} and loop.economy.parted == {"charcoal"}
    loop.run(loop.economy.time + 1)
    assert there(loop.economy, "charcoal") == 0 and loop.economy.cards[CardId("tongs")] is not None


def test_a_card_that_waits_for_a_stopped_maker_runs_once_it_has_an_hours_worth() -> None:
    """So it never stands idle at a store that could give it its pace."""
    assert left_over(3).now().table.hands == {"smelt": 1}


def test_the_card_higher_in_the_mix_pays_first() -> None:
    """Ruling 336."""
    builds = tuple(replace(card(name), inputs=(Case(ALWAYS, {StoreId("logs"): Fraction(4)}),), stages=1) for name in ("shed", "gate"))
    made = small(cards=builds)
    for order in (("shed", "gate"), ("gate", "shed")):
        mix = Mix(MixId("own"), "own", tuple(CardShare(CardId(c), 5000) for c in order))
        loop = Played(replace(holding(logs=5), mixes=(mix,), days={PLAYER: Day(mix.id)}), made, OPEN)
        loop.run(1)
        assert [c for c, state in loop.economy.cards.items() if state.work or state.stage] == [order[0]]
