"""What stands somewhere and is carried off (492): it goes down by what came home, and is none of the town's stores."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.ids import EffectId, StateId
from ashfall_app.economy.limits.later import LATER, POOLS
from ashfall_app.economy.plan import plan_of
from ashfall_app.game.api import new_save
from ashfall_app.game.known import Seam
from ashfall_app.game.show.desk import desk
from tests.economy.small import HOUR, begun
from tests.economy.towns import holding
from tests.story.conftest import made

__all__ = ["made"]
ROW = EffectId("iv-5/r_row_jars")


@pytest.mark.parametrize(("home", "left"), [(0, 24), (3, 21), (23, 1)])
def test_what_is_left_goes_down_by_what_came_home(made: Catalogue, home: int, left: int) -> None:
    save = new_save(made, 7, 20 * HOUR)
    save = replace(save, story=replace(save.story, states={**save.story.states, StateId("jars"): home}))
    [line] = [line for lines in made.lines.values() for line in lines if line.id == "row_jars_left"]
    assert f"still in the row: {left}." in desk(save, made, Seam()).text(line)


def test_what_stands_there_never_comes_into_the_towns_stores(made: Catalogue) -> None:
    opens = replace(made.effects[ROW], when=ALWAYS)
    town = begun(holding(), replace(made, effects={opens.id: opens}, cards={}, people={}))
    assert town.run(HOUR) is None
    assert ROW not in LATER and ROW not in {e.id for e in plan_of(made).at_once}
    assert "game:chandlery_jars" not in town.economy.stores and not POOLS & made.stores
