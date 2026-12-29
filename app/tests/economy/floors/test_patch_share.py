"""II-2: 72 charcoal a day are burned at the post, and one basket in three is Marian's, so the town has 48. Once the post
stands, neither counts. Building on the patch is taking her terms: `patch_terms` is worked out from the site."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import EffectId
from tests.economy.small import HOUR, begun, there, through
from tests.economy.towns import holding

COAL, SHARE, OVER = "ii-2/r_site_patch_coal", "ii-2/r_site_patch_share", "ii-4/r_patch_over"
BURNING: dict[Name, Value] = {(Fact.OPENED, "ii-2"): True, (Fact.OPENED, "ii-4"): True, (Fact.STATE, "site"): "patch",
                              (Fact.STAGE, "post_patch"): 1}


def eight_hours(made: Catalogue, facts: dict[Name, Value], stock: int = 0, steps: int = 1, names: tuple[str, ...] = (COAL, SHARE, OVER)) -> int:
    effects = {e.id: e for e in (made.effects[EffectId(n)] for n in names)}
    loop = begun(holding(charcoal=stock), replace(made, effects=effects, cards={}, people={}), facts)
    for n in range(1, steps + 1):
        through(loop, 8 * HOUR * n // steps)
    return int(there(loop.economy, "charcoal"))


@pytest.mark.parametrize("steps", [1, 8])  # 8 hours: the store has room for 36, which a whole day would fill
def test_a_third_comes_off(made: Catalogue, steps: int) -> None:
    assert eight_hours(made, BURNING, steps=steps, names=(COAL, OVER)) == 24
    assert eight_hours(made, BURNING, steps=steps) == 16


def test_nothing_comes_once_the_post_stands(made: Catalogue) -> None:
    assert eight_hours(made, {**BURNING, (Fact.SEEN, "post_stands"): True}, stock=5) == 5


def test_nothing_is_taken_before_the_first_stage(made: Catalogue) -> None:
    assert eight_hours(made, {**BURNING, (Fact.STAGE, "post_patch"): 0}, stock=5) == 5


@pytest.mark.parametrize("stock", [30, 36])  # nearly full, and full
def test_what_is_in_the_store_is_never_part_of_the_share(made: Catalogue, stock: int) -> None:
    assert eight_hours(made, BURNING, stock=stock) == 36
