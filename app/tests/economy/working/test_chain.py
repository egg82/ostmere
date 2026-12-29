"""The first working gives a set amount along the player's order (EN58, EN122)."""
from collections.abc import Callable

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.facts import KeptFacts
from ashfall_app.economy.working.chain import Chain, Gets, chain_of
from ashfall_app.economy.plan import plan_of
from tests.economy.working import chain_sums
from tests.economy.working.chain_sums import Sum
from tests.economy.towns import Told

LETTER = {Gets.WHOLE: "W", Gets.LESSER: "l", Gets.COLD: "c"}
NAMED = {"stones": "sick", "lamps": "sick", "sickbed": "sick", "watch": "camp_lamps"}


def written(chain: Chain | None) -> str:
    return "" if chain is None else "".join(LETTER[f.gets] for f in chain.fed)


@pytest.mark.parametrize(("sums", "rows"), [(chain_sums.third, 39), (chain_sums.sick, 110), (chain_sums.fifth, 110)])
def test_each_worked_sum_of_the_sheets(made: Catalogue, sums: Callable[[], list[Sum]], rows: int) -> None:
    wrong, asked, table = list[str](), 0, sums()
    assert len(table) >= rows
    for row in table:
        for season, cells in row.gets:
            facts, settings = chain_sums.told(made, row.things, season)
            assert len(cells) == 4
            for feeds, cell in enumerate(cells):
                chain = chain_of(plan_of(made), facts, settings, feeds)
                assert chain is not None
                names = [NAMED.get(t.rstrip("*"), t.rstrip("*")) for t in row.things]
                asked += 1
                if [f.thing for f in chain.fed] != names or written(chain) != cell:
                    wrong.append(f"{row.things} {season} {feeds}: {cell}, not {written(chain)} of {[f.thing for f in chain.fed]}")
    assert not wrong, f"{len(wrong)} of {asked}: {wrong[:5]}"


def test_after_the_second_working_everything_has_its_whole_need(made: Catalogue) -> None:
    things = ("forge", "post", "wall", "floor")
    for second, gets in ((False, "WcWc"), (True, "WWWW")):
        assert written(chain_of(plan_of(made), *chain_sums.told(made, things, {"season": "clear"}, second), 0)) == gets


def test_nothing_is_given_before_the_working_stands(made: Catalogue) -> None:
    assert chain_of(plan_of(made), KeptFacts({}, {}, Told({})), {}, 0) is None
