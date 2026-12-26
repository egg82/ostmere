"""The rates on iii-5's hunt, on the real catalogue (E10)."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.ids import BeatId, EffectId, StretchId
from ashfall_app.design.saying.sums import comes_to
from ashfall_app.economy.cardlife.one_round import makes
from ashfall_app.economy.limits.later import LATER
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.plan import plan_of
from ashfall_app.economy.state import CardState
from ashfall_app.economy.steps import apply
from ashfall_app.economy.stores import amount_in
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.blanks import numbers
from ashfall_app.game.joint import facts_of as facts_in
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.story.state import Since
from tests.design.saying.test_counted_names import begun, one_stage, worked
from tests.economy.towns import facts_of, holding

HUNT = CardId("hunt_melt")


@pytest.fixture(scope="module")
def ready(made: Catalogue) -> Save:
    """A new save with iii-5 open, and what is worked out from the catalogue at first use already worked out."""
    plan_of(made).on_pay
    save = begun(made)
    return replace(save, story=replace(save.story, opened=save.story.opened | {StretchId("iii-5")}))


@pytest.mark.parametrize(("hunted", "done", "meals", "hides"), [(0, False, 240, 6), (2, False, 120, 3), (0, True, 240, 6), (2, True, 120, 3)])
def test_r_melt_small_halves_the_row_and_the_pay_of_a_herd_cut_down_before(made: Catalogue, hunted: int, done: bool,
                                                                          meals: int, hides: int) -> None:
    facts = {(Fact.OPENED, "iii-5"): True, (Fact.STAGE, "hunt_deer"): hunted, (Fact.DONE, str(HUNT)): done}
    card = made.cards[HUNT]
    before = replace(holding(), cards={HUNT: CardState(stage=(card.stages or 0) - 1)})
    town = Loop(before, made, facts_of(made, facts)).now().town
    row = makes(town, card)
    assert (row[StoreId("meals")], row[StoreId("hides")]) == (units(meals), units(hides))
    if done:
        paid = apply(holding(), made, facts_of(made, facts), tuple(pay for pay, _ in card.pays)).moved
        assert paid[StoreId("hides")] == units(hides)  # An empty town has no room for the meals.


@pytest.mark.parametrize(("stages", "hides"), [(0, 6), (2, 3)])
def test_r_melt_small_acts_as_the_hunt_itself_comes_home(made: Catalogue, ready: Save, stages: int, hides: int) -> None:
    save = worked(ready, hunt_deer=stages, hunt_melt=(made.cards[HUNT].stages or 0) - 1)
    assert amount_in(one_stage(made, save, str(HUNT), 1).economy, StoreId("hides")) == units(hides)


@pytest.mark.parametrize(("hunted", "after", "next_"), [(0, 6, 24), (2, 4, 16)])
def test_the_next_clears_deer_are_worked_out_by_r_melt_after_and_r_melt_next(made: Catalogue, hunted: int, after: int, next_: int) -> None:
    """The texts of iii-5 say them, of the deer on the grass now, once each."""
    assert not LATER & {EffectId("iii-5/r_melt_after"), EffectId("iii-5/r_melt_next")}
    save = worked(begun(made), hunt_deer=hunted)
    save = replace(save, story=replace(save.story, seen={**save.story.seen, BeatId("X1"): Since(0, 0)}))
    kept = facts_in(save, made, Seam())
    assert isinstance(kept, KeptFacts)
    said = {text: comes_to(one.body, kept, numbers(save, made, Seam()), lambda _, value: str(value))
            for text, one in made.sums.items() if "rate:iii-5/r_melt_" in text}
    assert said == {"round(game:herd_deer * rate:iii-5/r_melt_after)": after, "round(game:herd_deer * rate:iii-5/r_melt_next)": next_}


def test_the_two_of_the_next_clear_change_no_pay_card_or_store(made: Catalogue) -> None:
    plan = plan_of(made)
    acting = {e.id for by in (plan.on_pay, plan.on_card, plan.with_card) for rates in by.values() for e in rates} | {
        e.id for e in (*plan.scaling, *plan.at_once)}
    assert [name for name in ("r_melt_small", "r_melt_after", "r_melt_next") if f"iii-5/{name}" in acting] == ["r_melt_small"]
