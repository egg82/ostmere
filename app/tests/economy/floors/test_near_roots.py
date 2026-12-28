"""i-6, on the real cards and rates: `near_roots` stands at 400, goes down by one for each root that `dig_roots` brings in, and
the pace falls as it passes 200 and 1."""
from collections.abc import Mapping
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import EffectId
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import new_save
from tests.economy.small import DAY, OPEN, Played, begun, there, through
from tests.economy.towns import holding

DUG: dict[Name, Value] = {**OPEN, (Fact.OPENED, "i-1"): True, (Fact.OPENED, "i-6"): True, (Fact.STATE, "season"): "clear",
                          (Fact.SEEN, "B14"): True}
RATES = ("r_near_dug", "r_near_full", "r_near_thin", "r_near_gone")


def town(made: Catalogue, facts: Mapping[Name, Value], near: int = 400, hands: int = 1) -> Played:
    effects = {EffectId(f"i-6/{name}"): made.effects[EffectId(f"i-6/{name}")] for name in RATES}
    only = replace(made, cards={CardId("dig_roots"): made.cards[CardId("dig_roots")]}, effects=effects, people={})
    return begun(holding(near_roots=near, roots=0), only, facts, {"dig_roots": hands})


def pace(loop: Played) -> float:
    return float(sum(line.want for line in loop.now().table.lines if line.source == "dig_roots" and line.store == "roots"))


def test_a_root_less_for_each_brought_in_and_the_pace_falls_where_it_passes_a_mark(made: Catalogue) -> None:
    """Nobody is here to eat, so the digging ends with the roots full."""
    for near, slower in ((203, 4), (3, 2.4)):
        one, steps, idle = town(made, DUG, near), town(made, DUG, near), town(made, DUG, near, hands=0)
        through(one, DAY)
        for to in range(420, DAY, 420):
            through(steps, to)
        through(steps, DAY)
        through(idle, DAY)
        brought = there(one.economy, "roots")
        assert brought > 3 and there(one.economy, "near_roots") == there(steps.economy, "near_roots")
        assert there(idle.economy, "near_roots") == near
        if near == 203:
            assert abs(there(one.economy, "near_roots") - (near - brought)) < 0.01  # A store fills at a whole second.
        early = town(made, DUG, near)
        through(early, 1860)
        assert pace(early) == slower


def test_a_new_town_has_400(made: Catalogue) -> None:
    assert there(new_save(made, 1, 40_000).economy, "near_roots") == 400
