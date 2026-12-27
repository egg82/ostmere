"""What cures a need that a burning store fills, and the line that says the store is out."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.effects import On
from ashfall_app.design.ids import StateId
from ashfall_app.design.opening.needs import Need, NeedFill, NeedTold, Tone
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.game.api import view
from tests.economy.small import rate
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
