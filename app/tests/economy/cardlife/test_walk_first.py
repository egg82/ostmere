"""841, EN111: what a walk eats first. Walked strips while they last, where they are what the walkers carry, then dried mushrooms,
then what the kitchen gives."""
from collections.abc import Mapping
from dataclasses import replace

import pytest

from ashfall_app.design.cards import ByParty, Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Fact
from ashfall_app.design.effects import CardTarget
from ashfall_app.design.ids import EffectId
from ashfall_app.economy.cardlife import one_round
from ashfall_app.economy.cards import Wait, send, state_of, waits
from ashfall_app.economy.state import CardState, Economy
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from tests.economy.small import Played, begun, there
from tests.economy.towns import holding

MEALS, STRIPS = StoreId("meals"), StoreId("smoked_strips")
CAPS, WALKED = StoreId("dried_caps"), StoreId("walked_meat")
CHARWOOD = StoreId("charwood")


def walks(made: Catalogue) -> list[Card]:
    """Every card that the mushrooms' rate counts and whose own price has strips."""
    named = made.effects[EffectId("ii-1/r_walk_caps")].each
    return [c for c in made.cards.values() if CardTarget(c.id) in named and any(STRIPS in case.value for case in c.inputs)]


def town_of(made: Catalogue, cards: list[Card], kitchen: str, food: str, economy: Economy) -> Played:
    rates = {name: e for name, e in made.effects.items() if name.startswith("ii-1/r_walk")}
    only = replace(made, cards={c.id: replace(c, when=ALWAYS, needs={}) for c in cards}, effects=rates, people={})
    facts = {(Fact.OPENED, "ii-1"): True, (Fact.OPENED, "one"): True, **{(Fact.OPENED, c.stretch): True for c in cards},
             (Fact.SEEN, "I1"): True, (Fact.STATE, "o_kitchen"): kitchen, (Fact.STATE, "walk_food"): food,
             (Fact.STATE, "o_bloom"): "pick"}
    return begun(economy, only, facts, out=12)


def split(total: int, kitchen: str, food: str, caps: int, walked: int) -> dict[StoreId, int]:
    first = min(total, walked) if food == "walked" else 0
    then = min(12, caps, total - first)
    rest = {MEALS if kitchen == "stewpot" else STRIPS: total - first - then}
    return {store: units(n) for store, n in {WALKED: first, CAPS: then, **rest}.items() if n}


def stock(cards: list[Card], count: int, **stores: int) -> Economy:
    economy = holding(**stores)
    for card in cards:
        assert isinstance(card.doer, ByParty)
        economy = send(economy, card.id, card.doer.come[:count]) if count else economy
    return economy


@pytest.mark.parametrize("food", ["walked", "plain"])
@pytest.mark.parametrize("kitchen", ["stewpot", "smokehouse"])
def test_the_price_takes_the_walked_then_the_mushrooms_then_the_kitchens(made: Catalogue, kitchen: str, food: str) -> None:
    cards = walks(made)
    assert len(cards) >= 8
    base = town_of(made, cards, kitchen, food, holding()).now().town
    for count in (0, 1, 3):
        for caps, walked in ((0, 0), (5, 0), (40, 5), (0, 5), (5, 90)):
            economy = stock(cards, count, dried_caps=caps, walked_meat=walked, meals=99, smoked_strips=99)
            town = replace(base, economy=economy)
            for card in cards:
                own = int(card.inputs[0].value[STRIPS])
                total = own + 6 * max(0, count - 2)
                row = town.plan.catalogue.cards[card.id]
                assert one_round.takes(town, row) == split(total, kitchen, food, caps, walked), (card.id, count, caps, walked)


def walk(made: Catalogue) -> Card:
    return walks(made)[0]


@pytest.mark.parametrize("kitchen", ["stewpot", "smokehouse"])
@pytest.mark.parametrize(("caps", "walked"), [(0, 0), (5, 5), (40, 90)])
def test_what_leaves_the_stores_is_the_price(made: Catalogue, kitchen: str, caps: int, walked: int) -> None:
    card = walk(made)
    had = {"dried_caps": caps, "walked_meat": walked, "meals": 99, "smoked_strips": 99}
    loop = town_of(made, [card], kitchen, "walked", stock([card], 3, **had))
    assert loop.run(1) is None
    took = split(int(card.inputs[0].value[STRIPS]) + 6, kitchen, "walked", caps, walked)
    assert state_of(loop.economy, card.id).paid == took
    assert {s: there(loop.economy, s) * units(1) for s in had} == {s: units(n) - took.get(StoreId(s), 0) for s, n in had.items()}


def test_a_walk_is_short_only_of_what_the_first_two_dont_cover(made: Catalogue) -> None:
    card = walk(made)
    own = int(card.inputs[0].value[STRIPS])
    for caps, short in ((own, False), (0, True)):
        loop = town_of(made, [card], "smokehouse", "plain", stock([card], 2, dried_caps=caps, smoked_strips=own - 12))
        town = loop.now().town
        assert (Wait.PILE in waits(town, town.plan.catalogue.cards[card.id])) is short, caps


def test_what_lies_in_the_pile_counts_and_is_taken_first(made: Catalogue) -> None:
    card = walk(made)
    own = int(card.inputs[0].value[STRIPS])
    saved = replace(stock([card], 2, smoked_strips=99), cards={card.id: CardState(pile={CAPS: units(5)})})
    loop = town_of(made, [card], "smokehouse", "plain", send(saved, card.id, card.doer.come[:2] if isinstance(card.doer, ByParty) else ()))
    assert loop.run(1) is None
    assert state_of(loop.economy, card.id).paid == {CAPS: units(5), STRIPS: units(own - 5)}
    assert CAPS not in state_of(loop.economy, card.id).pile and there(loop.economy, "smoked_strips") == 99 - (own - 5)


def test_a_walk_that_is_out_on_an_old_save_keeps_what_it_took(made: Catalogue) -> None:
    card = walk(made)
    old = town_of(made, [card], "smokehouse", "plain", stock([card], 2, smoked_strips=99))
    assert old.run(1) is None
    took = state_of(old.economy, card.id).paid
    stores = {**old.economy.stores, **holding(3600, dried_caps=40, walked_meat=90).stores}
    now = town_of(made, [card], "stewpot", "walked", replace(old.economy, stores=stores))
    assert set(took) == {STRIPS} and now.run(2) is None and state_of(now.economy, card.id).paid == took
    assert there(now.economy, "dried_caps") == 40 and there(now.economy, "walked_meat") == 90


def test_a_walk_on_walked_meat_brings_home_its_whole_load(made: Catalogue) -> None:
    card = walk(made)
    loads = dict[tuple[str, str], int]()
    for kitchen, food in (("smokehouse", "plain"), ("stewpot", "plain"), ("stewpot", "walked")):
        town = town_of(made, [card], kitchen, food, holding()).now().town
        loads[kitchen, food] = one_round.makes(town, town.plan.catalogue.cards[card.id])[CHARWOOD]
    whole = loads["smokehouse", "plain"]
    assert loads["stewpot", "walked"] == whole > loads["stewpot", "plain"]


def test_a_card_that_is_no_walk_keeps_asking_for_strips(made: Catalogue) -> None:
    tagged = made.effects[EffectId("ii-1/r_walk_caps")].each
    others = [c for c in made.cards.values() if CardTarget(c.id) not in tagged and any(STRIPS in case.value for case in c.inputs)]
    assert others
    takes = list[dict[CardId, Mapping[StoreId, int]]]()
    for economy in (holding(smoked_strips=99, meals=99), holding(dried_caps=40, walked_meat=90, smoked_strips=99, meals=99)):
        town = town_of(made, others, "stewpot", "walked", economy).now().town
        takes.append({card.id: one_round.takes(town, town.plan.catalogue.cards[card.id]) for card in others})
    assert takes[0] == takes[1] and any(STRIPS in price for price in takes[1].values())


def test_each_load_strung_up_is_put_by_as_it_comes_off_the_pot(made: Catalogue) -> None:
    pick = made.cards[CardId("pick_bloom")]
    rates = {name: e for name, e in made.effects.items() if name.startswith("i-3/")}
    only = replace(made, cards={pick.id: replace(pick, when=ALWAYS, needs={})}, effects=rates, people={})
    facts = {(Fact.OPENED, "i-3"): True, (Fact.OPENED, pick.stretch): True, (Fact.OPENED, "one"): True,
             (Fact.STATE, "caps_way"): "dry", (Fact.STATE, "o_bloom"): "pick"}
    loop = begun(holding(meals=200), only, facts, hands={"pick_bloom": 1})
    while loop.run(20 * 3600) is not None:
        pass
    assert state_of(loop.economy, pick.id).stage == pick.stages
    assert there(loop.economy, "dried_caps") == 200 - there(loop.economy, "meals") > 0
