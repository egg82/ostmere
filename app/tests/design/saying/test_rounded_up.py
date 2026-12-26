"""774: a store whose row in ui-words says `rounds: up` is said rounded up, so that 0 is only said when none is left."""
from dataclasses import replace

import pytest
from tests.story import small as story

from ashfall_app.design.catalogue import Catalogue, Sum
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.ids import SumId
from ashfall_app.design.records import Blank, Line, Slot
from ashfall_app.design.sum_language import Ref
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.api import new_save
from ashfall_app.game.blanks import spoken
from ashfall_app.game.known import Seam

JARS = StoreId("jars")


def said(made: Catalogue, tenths: int) -> str:
    """A line of the town's with a blank that is the store itself."""
    sum_id = SumId("test-jars")
    book = replace(made, sums={**made.sums, sum_id: Sum(sum_id, Ref("store", (str(JARS),), "store:jars"))})
    real = next(line for lines in made.lines.values() for line in lines)
    line: Line = replace(real, where=Slot.SCREEN, who="elder", text="{n} left.", blanks={"n": Blank((Case(ALWAYS, sum_id),), "words", zero="none")})
    save = story.with_states(new_save(made, 7, 20 * 3600))
    economy = save.economy
    held = replace(save, economy=replace(economy, stores={**economy.stores, JARS: put(tenths * QUANTITY_SCALE // 10, economy.time)}))
    return spoken(held, book, line, Seam())


@pytest.mark.parametrize(("tenths", "says"), [(0, "none left."), (1, "one left."), (10, "one left."), (11, "two left.")])
def test_774_a_line_that_says_the_jars_says_them_rounded_up(made: Catalogue, tenths: int, says: str) -> None:
    assert said(made, tenths).lower() == says


def test_774_the_sheets_say_which_stores_are_said_so(made: Catalogue) -> None:
    assert made.rounded_up == {JARS}
