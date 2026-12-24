"""What the sheets of the first five stretches say by a state, on the real catalogue."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Value
from ashfall_app.design.evaluate import first
from ashfall_app.design.ids import BeatId
from ashfall_app.economy.changes import price
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId, OfferId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.calendar import since
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from tests.design.saying.test_counted_names import asked, begun, past_opening
from tests.story import small as story


def town(made: Catalogue, **states: Value) -> Save:
    return story.with_states(past_opening(begun(made), made), **states)


def staged(save: Save, card: str, stage: int) -> Save:
    return replace(save, economy=replace(save.economy, cards={**save.economy.cards, CardId(card): CardState(stage)}))


@pytest.mark.parametrize(("lye", "pelts"), [(0, 6), (1, 4)])
def test_the_covers_cost_fewer_pelts_once_they_are_cured(made: Catalogue, lye: int, pelts: int) -> None:
    """Taken by hand, left and changed to alike."""
    save, question = staged(town(made), "make_lye", lye), made.questions[OfferId("o_frost")]
    facts = facts_of(save, made, Seam())
    at = Loop(save.economy, made, facts).now().town
    assert question.left is not None
    asks = [*(a.cost for a in (*question.answers, *question.changes) if a.id == "covers"), question.left.cost]
    assert [price(at, first(cost, facts.holds) or ()) for cost in asks] == [{StoreId("pelts"): units(pelts)}] * 3


def test_the_cellar_is_used_for_what_it_is_meant_for_once_somebody_has_been_down(made: Catalogue) -> None:
    def used(save: Save) -> object:
        return facts_of(save, made, Seam()).value((Fact.STATE, "cellar_use"))
    for use in ("cold", "roots"):
        save = town(made, cellar_for=use)
        down = replace(save, story=replace(save.story, seen={**save.story.seen, BeatId("B12"): since(save.calendar)}))
        assert (used(save), used(down)) == (None, use)


def test_the_first_two_parts_of_the_cellar_go_twice_as_fast(made: Catalogue) -> None:
    card = made.cards[CardId("dig_cellar")]
    took = [first(card.work_hh, facts_of(staged(town(made), card.id, n), made, Seam()).holds) for n in range(4)]
    assert took == [6, 6, Fraction(25, 2), Fraction(25, 2)]


def test_the_stones_of_a_night_are_said_before_and_after_the_answer_that_starts_them(made: Catalogue) -> None:
    assert [asked(made, town(made, **{k: v}), "bank_stones") for k, v in (("player_is", "town"), ("bank_way", "his"))] == [12, 12]
