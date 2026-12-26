"""The rates on iii-5's hunt, on the real catalogue (E10)."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact
from ashfall_app.design.ids import StretchId
from ashfall_app.economy.cardlife.one_round import makes
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.state import CardState
from ashfall_app.economy.steps import apply
from ashfall_app.economy.stores import amount_in
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from tests.design.saying.test_counted_names import begun, one_stage, worked
from tests.economy.towns import facts_of, holding

HUNT = CardId("hunt_melt")


@pytest.mark.parametrize(("hunted", "done", "meals", "hides"), [(0, False, 240, 6), (2, False, 120, 3), (0, True, 240, 6), (2, True, 120, 3)])
def test_r_melt_small_halves_the_row_and_the_pay_of_a_herd_cut_down_before(made: Catalogue, hunted: int, done: bool,
                                                                          meals: int, hides: int) -> None:
    facts = {(Fact.OPENED, "iii-5"): True, (Fact.STAGE, "hunt_deer"): hunted, (Fact.DONE, str(HUNT)): done}
    card = made.cards[HUNT]
    before = replace(holding(), cards={HUNT: CardState(stage=(card.stages or 0) - 1)})
    town = Loop(before, made, facts_of(made, facts)).now().town
    row = makes(town, card)
    assert (row["meals"], row["hides"]) == (units(meals), units(hides))
    if done:
        paid = apply(holding(), made, facts_of(made, facts), tuple(pay for pay, _ in card.pays)).moved
        assert paid["hides"] == units(hides)  # An empty town has no room for the meals.


def test_r_melt_small_acts_as_the_hunt_itself_comes_home(made: Catalogue) -> None:
    got = []
    for stages in (0, 2):
        save = worked(begun(made), hunt_deer=stages, hunt_melt=(made.cards[HUNT].stages or 0) - 1)
        save = replace(save, story=replace(save.story, opened=save.story.opened | {StretchId("iii-5")}))
        got.append(amount_in(one_stage(made, save, str(HUNT), 1).economy, StoreId("hides")))
    assert got == [units(6), units(3)]
