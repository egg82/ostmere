"""A night of wood is what the fires burn of it in a day and its night as they stand, taken once (760). The burnings and the
night's fire are all counted so. A burning takes what is there, and an answer isn't given until there is a whole night (780)."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.effects import On, Per
from ashfall_app.design.ids import EffectId
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import apply
from ashfall_app.engine.core.ids import OfferId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.actions import Refusal, Why
from ashfall_app.game.answers import refused
from ashfall_app.game.known import FromEconomy
from ashfall_app.story.questions import Choice
from tests.economy.small import HOUR, begun, rate, there
from tests.economy.towns import facts_of, holding

BURNINGS = ["ii-3/r_robert_wood", "iv-4/r_ambrose_wood"]
FIRES = (rate("hearth", On.NEED, "dry_wood", 9, Per.NIGHT), rate("pans", On.NEED, "dry_wood", 1, Per.HOUR))
"""9 a night and 1 an hour: a night of wood is 33."""
NIGHTLY = (rate("hearth", On.NEED, "dry_wood", 9, Per.NIGHT), rate("oven", On.NEED, "dry_wood", 24, Per.NIGHT))
"""The same 33, none of it taken before the dawn, so that only the night's take shows."""


def burnt(made: Catalogue, name: str, stock: int, fires: bool = True) -> Economy:
    """The burning's take alone, with fires that hold but take nothing in the hour that runs."""
    one = replace(made.effects[EffectId(name)], when=ALWAYS)
    effects = (one, *(NIGHTLY if fires else ()))
    town = replace(made, effects={e.id: e for e in effects}, cards={}, people={})
    loop = begun(holding(dry_wood=stock), town)
    assert loop.run(HOUR) is None
    return loop.economy


@pytest.mark.parametrize("name", BURNINGS)
@pytest.mark.parametrize(("stock", "left"), [(0, 0), (20, 0), (33, 0), (100, 67)])
def test_the_burning_takes_a_night_of_the_fires_as_they_are(made: Catalogue, name: str, stock: int, left: int) -> None:
    economy = burnt(made, name, stock)
    assert economy.stores[StoreId("dry_wood")].start_value == left * QUANTITY_SCALE


@pytest.mark.parametrize("name", BURNINGS)
def test_it_is_taken_once(made: Catalogue, name: str) -> None:
    one = replace(made.effects[EffectId(name)], when=ALWAYS)
    town = replace(made, effects={e.id: e for e in (one, *NIGHTLY)}, cards={}, people={})
    first = burnt(made, name, 100)
    loop = begun(first, town)
    assert loop.run(HOUR) is None
    assert loop.economy.spent[one.id] == 1 and there(loop.economy, "dry_wood") == 67


def test_no_fire_no_wood(made: Catalogue) -> None:
    assert there(burnt(made, BURNINGS[0], 100, fires=False), "dry_wood") == 100


@pytest.mark.parametrize(("stock", "short"), [(0, 33), (20, 13), (33, 0), (100, 0)])
def test_the_answer_waits_for_the_whole_night_and_says_what_is_short(made: Catalogue, stock: int, short: int) -> None:
    answer = made.questions[OfferId("o_birth_lamp")].answers[2]
    town = replace(made, effects={e.id: e for e in FIRES}, cards={}, people={})
    choice = Choice(answer, True, None, answer.cost[0].value, False)
    refusal = refused(choice, FromEconomy(holding(dry_wood=stock), town), facts_of(town, {}))
    assert refusal == (Refusal(Why.SHORT, short=((StoreId("dry_wood"), short * QUANTITY_SCALE),)) if short else None)


@pytest.mark.parametrize(("stock", "left"), [(0, 0), (20, 0), (100, 67)])
def test_a_cost_that_is_paid_anyway_takes_what_is_there(made: Catalogue, stock: int, left: int) -> None:
    """What a question's `left` does never waits for the store."""
    cost = made.questions[OfferId("o_birth_lamp")].answers[2].cost[0].value
    town = replace(made, effects={e.id: e for e in FIRES}, cards={}, people={})
    paid = apply(holding(dry_wood=stock), town, facts_of(town, {}), cost).economy
    assert there(paid, "dry_wood") == left
