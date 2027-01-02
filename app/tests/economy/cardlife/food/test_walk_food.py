"""839 c: once the pot is the kitchen, a walk takes meals where it took smoked strips, by ii-1's two rates."""
from dataclasses import replace

import pytest

from ashfall_app.design.cards import ByParty, Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Fact
from ashfall_app.design.effects import CardTarget
from ashfall_app.design.evaluate import first, holds
from ashfall_app.design.ids import PLAYER, EffectId
from ashfall_app.economy.cardlife import one_round
from ashfall_app.economy.cards import Wait, goes_now, send, state_of, waits
from ashfall_app.economy.state import CardState, Economy
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import units
from tests.economy.small import Played, begun, there
from tests.economy.towns import holding

MEALS, STRIPS = StoreId("meals"), StoreId("smoked_strips")


def walks(made: Catalogue) -> list[Card]:
    """Every card that the two rates name and whose own price has strips."""
    named = made.effects[EffectId("ii-1/r_walk_stew_raw")].each
    return [c for c in made.cards.values() if CardTarget(c.id) in named and any(STRIPS in case.value for case in c.inputs)]


def town_of(made: Catalogue, card: Card, kitchen: str, economy: Economy | None = None, **stock: int) -> Played:
    rates = {name: e for name, e in made.effects.items() if name.startswith("ii-1/") and not (e.after and e.after.card)}
    only = replace(made, cards={card.id: replace(card, when=ALWAYS, needs={})}, effects=rates, people={})
    facts = {(Fact.OPENED, "ii-1"): True, (Fact.OPENED, card.stretch): True, (Fact.OPENED, "one"): True,
             (Fact.SEEN, "I1"): True, (Fact.STATE, "o_kitchen"): kitchen}
    return begun(economy or holding(**stock), only, facts, out=12)


@pytest.mark.parametrize("kitchen", ["stewpot", "smokehouse"])
def test_every_walk_takes_its_food_from_what_the_kitchen_makes(made: Catalogue, kitchen: str) -> None:
    cards, stewed = walks(made), kitchen == "stewpot"
    assert len(cards) >= 8
    store, other = (MEALS, STRIPS) if stewed else (STRIPS, MEALS)
    for card in cards:
        assert isinstance(card.doer, ByParty)
        own = int(card.inputs[0].value[STRIPS])
        row = town_of(made, card, kitchen).now().town
        assert one_round.takes(row, row.plan.catalogue.cards[card.id]) == {store: units(own)}, card.id
        count = len(card.doer.come[:4])
        stock = send(holding(meals=40, smoked_strips=40), card.id, card.doer.come[:count])
        loop = town_of(made, card, kitchen, stock)
        assert loop.run(1) is None
        eats = units(own + 6 * (count - 2))
        assert state_of(loop.economy, card.id).paid == {store: eats} and there(loop.economy, other) == 40, card.id


def test_a_price_by_the_head_is_that_of_the_party_that_leaves(made: Catalogue) -> None:
    """What is shown, waited for and paid. Not one of them falls silently to the price of one person."""
    counted = [c for c in made.cards.values() if c.inputs and {n for case in c.inputs for n in case.when.reads} == {(Fact.PARTY, c.id)}]
    assert len(counted) >= 15
    met = set[tuple[str, int]]()
    for card in counted:
        assert isinstance(card.doer, ByParty)
        for count in range(1, 5):
            price = {store: units(int(n)) for store, n in (first(card.inputs, lambda when: holds(when, lambda _: count)) or {}).items()}
            people = tuple(p for p in card.doer.come if p != PLAYER)[:count]
            for less in (0, 1):
                stock = send(holding(meals=price[MEALS] // units(1) - less, fat=99, damp_wood=999), card.id, people)
                loop = town_of(replace(made, effects={}), card, "stewpot", stock)
                town = loop.now().town
                row = town.plan.catalogue.cards[card.id]
                if (trip := goes_now(town, row)) is None:
                    continue
                assert trip.people == people and one_round.takes(town, row) == price, (card.id, count)
                assert loop.run(1) is None and state_of(loop.economy, card.id).paid == ({} if less else price), (card.id, count)
                met.add((card.id, count))
    assert len({card for card, count in met if count > 1}) == len(counted)


def test_a_walk_with_the_pot_waits_for_meals_and_piles_them(made: Catalogue) -> None:
    card = walks(made)[0]
    assert isinstance(card.doer, ByParty)
    loop = town_of(made, card, "stewpot", send(holding(meals=1, smoked_strips=99), card.id, card.doer.come[:2]))
    assert loop.run(1) is None
    town = loop.now().town
    there_now = town.plan.catalogue.cards[card.id]
    assert waits(town, there_now)[0] is Wait.PILE and set(one_round.takes(town, there_now)) == {MEALS}
    assert there(loop.economy, "smoked_strips") == 99 and state_of(loop.economy, card.id).work is None


def test_strips_laid_by_go_back_once_the_pot_is_up_or_the_walk_is_done(made: Catalogue) -> None:
    card = walks(made)[0]
    saved = replace(holding(smoked_strips=3), cards={card.id: CardState(pile={STRIPS: units(5)})})
    loop = town_of(made, card, "stewpot", saved)
    assert loop.run(1) is None
    assert there(loop.economy, "smoked_strips") == 8 and STRIPS not in state_of(loop.economy, card.id).pile
    kept = town_of(made, card, "smokehouse", saved)
    assert kept.run(1) is None and state_of(kept.economy, card.id).pile == {STRIPS: units(5)}
    over = town_of(made, card, "smokehouse", replace(saved, cards={card.id: CardState(stage=card.stages or 0, pile={STRIPS: units(5)})}))
    assert over.run(1) is None
    assert there(over.economy, "smoked_strips") == 8 and not state_of(over.economy, card.id).pile


def test_a_walk_that_is_out_keeps_the_strips_it_took(made: Catalogue) -> None:
    card = walks(made)[0]
    assert isinstance(card.doer, ByParty)
    out = town_of(made, card, "smokehouse", send(holding(meals=3, smoked_strips=40), card.id, card.doer.come[:2]))
    assert out.run(1) is None
    took = state_of(out.economy, card.id).paid
    now = town_of(made, card, "stewpot", out.economy)
    assert set(took) == {STRIPS} and now.run(2) is None and state_of(now.economy, card.id).paid == took
    assert there(now.economy, "smoked_strips") == there(out.economy, "smoked_strips")
