"""What the working saves at the forge and the galleries before the lists (779): the whole saving while it reaches the whole need,
half while it reaches the lesser, nothing while it reaches neither. At the beds only the whole need gives more (EN115)."""
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Value
from ashfall_app.design.ids import EffectId
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.stores import acts, line_use, scaled
from ashfall_app.engine.core.ids import CardId, StoreId
from tests.economy.towns import facts_of
from tests.economy.working.test_feeding import Town, told

IRON, CHARCOAL = StoreId("iron"), StoreId("charcoal")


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


@pytest.mark.parametrize("says, times", [({}, Fraction(3, 2)), ({"chain_way": "low"}, Fraction(1)), ({"lists_on": True}, Fraction(3, 2))])
def test_the_beds_give_more_only_while_the_working_warms_them(made: Catalogue, says: dict[str, Value], times: Fraction) -> None:
    town = Town(made, 0, anchor_at="beds", o_hand="quick", **says)
    town.light()
    assert scaled(town.loop().now().town, made.effects[EffectId("ii-3/r_seed_two")], StoreId("meals")) == times
