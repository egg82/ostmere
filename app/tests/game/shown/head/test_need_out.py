"""What cures a need that a burning store fills, and the line that says the store is out."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.effects import On
from ashfall_app.design.ids import PLAYER, StateId
from ashfall_app.design.opening.needs import Need, NeedFill, NeedTold, Tone
from ashfall_app.design.parts.levels import Level, Measures
from ashfall_app.economy.state import QueuedTap
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.actions import Send
from ashfall_app.game.api import Done, act, advance, view
from tests.economy.small import HOUR, rate
from tests.game.opening.cut_in.test_cut_in import FIRST, HUNGRY, SECOND, at_work, made as jobs_book
from tests.game.opening.rules.test_rule_on_need import CHOP, DOZE, begun, made as ruled_book
from tests.story import small

WALL = CardId("wall")


@pytest.mark.parametrize(("makes", "met"), [("dry_wood", (WALL, CHOP)), ("damp_wood", (WALL,))], ids=["what burns", "a step further back"])
def test_it_is_by_what_the_filling_rate_burns_and_goes_one_step(makes: str, met: tuple[CardId, ...]) -> None:
    """A build of a later stretch that brings what burns is one of them."""
    book = ruled_book()
    standing = book.cards[CHOP].standing
    assert standing
    chop = replace(book.cards[CHOP], brings={}, standing=replace(standing, makes=((StoreId(makes), Fraction(1)),)))
    burn = rate("burns", On.NEED, "dry_wood", 1)
    need = Need(StoreId("warmth"), NeedFill(burn.id, None, Fraction(1)), None, NeedTold(StateId("chilly"), ALWAYS, Tone.COLD, Fraction(1)))
    book = replace(book, cards={**book.cards, CHOP: chop}, effects={**book.effects, burn.id: burn}, needs=(*book.needs, need),
                   states={**book.states, StateId("chilly"): small.state("chilly")}, stores=book.stores | {StoreId("warmth"), StoreId(makes)},
                   screens=(*book.screens, *(replace(book.screens[1], id=f"{what}:chilly") for what in ("need", "need_cost"))))
    got = next(n.cards for n in view(begun(book), book).rule_needs if n.state == "chilly")
    assert DOZE not in got and got == met


@pytest.mark.parametrize("chilly", [True, False], ids=["while it is cold", "warm"])
def test_a_tap_of_a_job_that_gives_what_burns_takes_the_hands_from_one_that_cures_nothing(chilly: bool) -> None:
    book = jobs_book()
    burn = rate("burns", On.NEED, "dry_wood", 1)
    state = replace(HUNGRY, id=StateId("chilly"), level=Level(Measures.NEED, "warmth", True, Fraction(3), Fraction(6)))
    need = Need(StoreId("warmth"), NeedFill(burn.id, None, Fraction(1)), None, NeedTold(state.id, ALWAYS, Tone.COLD, Fraction(1)))
    second = replace(book.cards[SECOND], brings={StoreId("dry_wood"): Fraction(5)})
    words = tuple(replace(book.screens[1], id=f"{what}:chilly") for what in ("need", "need_cost"))
    book = replace(book, cards={**book.cards, SECOND: second}, effects={**book.effects, burn.id: burn}, needs=(*book.needs, need),
                   states={**book.states, state.id: state}, stores=book.stores | {StoreId("warmth"), StoreId("dry_wood")}, screens=(*book.screens, *words))
    save = at_work(book, fullness=9)
    save = replace(save, economy=replace(save.economy, stores={**save.economy.stores, StoreId("warmth"): Segment(HOUR, 0 if chilly else 9 * QUANTITY_SCALE, 0, None)}))
    save = advance(save, book, HOUR + 1).save
    got = act(save, book, HOUR + 1, Send(SECOND, ()), save.actions)
    assert isinstance(got, Done), got
    cut, waits = (QueuedTap(SECOND, began=0, taps=1), QueuedTap(FIRST, taps=1)), (QueuedTap(FIRST, began=0, taps=1), QueuedTap(SECOND, taps=1))
    assert (got.save.economy.days[PLAYER].tap, got.save.economy.orders.queue) == ((SECOND, cut) if chilly else (FIRST, waits))
