"""i-6, on the real cards and rates: `near_roots` stands at 400, the pot's digging takes 156 a day from B14, and `dig_roots`
goes on after it is empty."""
from collections.abc import Mapping
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import EffectId
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import new_save
from tests.economy.small import DAY, OPEN, Played, begun, counted, there, through
from tests.economy.towns import holding

BEFORE: dict[Name, Value] = {**OPEN, (Fact.OPENED, "i-1"): True, (Fact.OPENED, "i-6"): True, (Fact.STATE, "season"): "clear"}
DUG: dict[Name, Value] = {**BEFORE, (Fact.SEEN, "B14"): True}
RATES = ("r_near_dug", "r_near_full", "r_near_thin", "r_near_gone")


def town(made: Catalogue, facts: Mapping[Name, Value]) -> Played:
    effects = {EffectId(f"i-6/{name}"): made.effects[EffectId(f"i-6/{name}")] for name in RATES}
    only = replace(made, cards={CardId("dig_roots"): made.cards[CardId("dig_roots")]}, effects=effects, people={})
    return begun(holding(near_roots=400, roots=0), only, facts, {"dig_roots": 1})


def pace(loop: Played) -> float:
    return float(sum(line.want for line in loop.now().table.lines if line.source == "dig_roots" and line.store == "roots"))


def test_it_stands_until_b14_and_then_falls_by_the_day(made: Catalogue) -> None:
    before, after = town(made, BEFORE), town(made, DUG)
    through(before, DAY)
    through(after, DAY)
    assert (there(before.economy, "near_roots"), there(after.economy, "near_roots")) == (400, 244)
    assert counted(after, "near_roots") == 244


def test_the_digging_goes_on_after_it_is_empty(made: Catalogue) -> None:
    loop = town(made, DUG)
    through(loop, 4 * DAY)
    assert there(loop.economy, "near_roots") < 1 and counted(loop, "near_roots") == 0 and pace(loop) > 0


def test_a_new_town_has_400(made: Catalogue) -> None:
    assert there(new_save(made, 1, 40_000).economy, "near_roots") == 400
