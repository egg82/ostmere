"""What the working saves at the forge and the galleries before the lists (779): the whole saving while it reaches the whole need,
half while it reaches the lesser, nothing while it reaches neither. At the beds only the whole need gives more, and takes
pale ash for as long (EN115)."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Value
from ashfall_app.design.ids import EffectId
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.stores import acts, line_use, put, scaled
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from tests.economy.towns import facts_of
from tests.economy.working.test_feeding import Town, told

IRON, CHARCOAL = StoreId("iron"), StoreId("charcoal")
ASH, BEDS, MEALS = StoreId("pale_ash"), StoreId("beds"), StoreId("meals")
DAY = 86_400


def charcoal_an_iron(made: Catalogue, joined: bool, newest: str | None = None, /, **says: Value) -> Fraction:
    town = Town(made, 0, **says)
    town.light()
    facts = told(made, **town.says) | {(Fact.SEEN, "B29"): True, (Fact.DONE, "far_anchor"): joined}
    if newest:
        ids = [str(s.id) for s in made.stretches]
        facts |= {(Fact.OPENED, s): False for s in ids[ids.index(newest) + 1:]}
    use = line_use(Loop(town.economy, made, facts_of(made, facts)).now().town, made.cards[CardId("make_iron")], True)
    assert use is not None
    return dict(use.makes).get(CHARCOAL, Fraction(0)) / dict(use.makes)[IRON]


def fat_an_hour(made: Catalogue, **says: Value) -> Fraction:
    town = Town(made, 0, **says)
    town.light()
    now = town.loop().now().town
    saved = [e for e in now.plan.even if e.id.startswith("iii-4/r_at_gallery") and acts(now, e)]
    return sum((e.amount for e in saved if isinstance(e.amount, Fraction)), Fraction(0))


@pytest.mark.parametrize("says, joined, saved", [
    ({}, False, Fraction(1)),
    ({"season": "drift"}, False, Fraction(1, 2)),
    ({"post_order": "post"}, True, Fraction(0))])
def test_the_forge_saves_by_what_reaches_it(made: Catalogue, says: dict[str, Value], joined: bool, saved: Fraction) -> None:
    """Joined to it, and before it in the order, the post's fire leaves the forge cold."""
    assert charcoal_an_iron(made, joined, **says) == saved


def test_the_forge_saves_from_the_workings_own_stretch_on(made: Catalogue) -> None:
    """A rate counts once its own stretch is open, so the first day of the working has these already."""
    assert charcoal_an_iron(made, False, "iii-4") == 1


@pytest.mark.parametrize("says, saved", [({}, Fraction(1)), ({"chain_way": "low"}, Fraction(1, 2))])
def test_the_galleries_lamps_save_by_what_reaches_them(made: Catalogue, says: dict[str, Value], saved: Fraction) -> None:
    assert fat_an_hour(made, anchor_at="gallery", o_hand="lamp", **says) == saved


class Sown(Town):
    """Two beds that are sown and bearing, under the working."""

    def loop(self) -> Loop:
        facts = told(self.made, **self.says) | {(Fact.DONE, "beds_two"): True, (Fact.DAYS, "beds_two"): 4}
        return Loop(self.economy, self.made, facts_of(self.made, facts))

    def stock(self, **stores: int) -> None:
        there = {StoreId(s): put(units(n), self.economy.time) for s, n in stores.items()}
        self.economy = replace(self.economy, stores={**self.economy.stores, **there})

    def has(self, store: StoreId) -> float:
        now = self.loop()
        now.run(self.economy.time)
        return now.economy.stores[store].start_value / units(1)


@pytest.mark.parametrize("says, ash, times", [
    ({}, 1, Fraction(3, 2)), ({}, 0, Fraction(11, 10)), ({"chain_way": "low"}, 1, Fraction(1)), ({"lists_on": True}, 1, Fraction(3, 2))])
def test_the_beds_give_more_only_while_the_working_warms_them(made: Catalogue, says: dict[str, Value], ash: int, times: Fraction) -> None:
    town = Sown(made, 0, anchor_at="beds", o_hand="quick", **says)
    town.light()
    town.stock(pale_ash=ash)
    assert scaled(town.loop().now().town, made.effects[EffectId("ii-3/r_seed_two")], MEALS) == times


@pytest.mark.parametrize("steps", [1, 30])
def test_the_beds_eat_ash_and_give_the_full_gain_while_there_is_some(made: Catalogue, steps: int) -> None:
    """Two beds take 6 a week, so of 2 ash one is left after 7/6 days, under which there is none: 12 meals a day by 1.5 until then and by 1.1 after, and by 1.5 again once
    there is ash. Away in one step and in thirty is the same."""
    town = Sown(made, 0, anchor_at="beds", o_hand="quick")
    town.light()
    town.stock(beds=2, pale_ash=2, meals=0)

    def away(days: int) -> None:
        start = town.economy.time
        for step in range(1, steps + 1):
            town.go(start + days * DAY * step // steps)

    away(2)
    assert town.has(ASH) == pytest.approx(2 - 12 / 7, abs=0.01)
    assert town.has(MEALS) == pytest.approx(12 * (1.5 * 7 / 6 + 1.1 * 5 / 6), abs=0.01)
    town.stock(pale_ash=10, meals=0)
    away(1)
    assert town.has(ASH) == pytest.approx(10 - 6 / 7, abs=0.01)
    assert town.has(MEALS) == pytest.approx(12 * 1.5, abs=0.01)
