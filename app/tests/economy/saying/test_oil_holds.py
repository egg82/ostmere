"""723: how many days the oil store has at tonight's burn less what comes in, and the flag that says it doesn't fall."""
from itertools import product

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.saying.sums import NoNumber
from ashfall_app.design.sum_language import Ref
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.saying.numbers import TownNumbers
from ashfall_app.story.lines import versions
from tests.economy.saying.test_road_names import ROAD, SECOND
from tests.economy.towns import facts_of, holding, past

PLENTY: dict[Name, Value] = {(Fact.STATE, "o_cold"): "carry", (Fact.STATE, "spacing"): "third", (Fact.STATE, "lamps_1"): 2,
                             (Fact.STATE, "lamps_2"): 1, (Fact.STATE, "lamps_3"): 1, (Fact.STATE, "o_kitchen"): "renderer",
                             (Fact.STATE, "trade_take"): "oil", (Fact.STATE, "nets_way"): "traps"}
"""19 burned a night, the road's 4 with it, and 22 coming in."""


def told_by(made: Catalogue, oil: int, states: dict[Name, Value]) -> tuple[object, object]:
    lamps: dict[Name, Value] = {(Fact.STATE, name): n for name, n in SECOND.items()}
    economy, facts = past(holding(lamp_nights=oil), "iv-5/r_oil_start"), facts_of(made, ROAD | lamps | states)
    holds = Loop(economy, made, facts).now().town.facts.value((Fact.STATE, "oil_holds"))
    try:
        return holds, TownNumbers(economy, made, facts)(Ref("game", ("days_lamps_out",), "game:days_lamps_out"))
    except NoNumber:
        return holds, None


@pytest.mark.parametrize(("states", "oil", "said"), [
    ({}, 63, (False, 3)),   # 27 burned, 6 of tallow coming in
    ({(Fact.STATE, "nets_way"): "traps"}, 63, (False, 4)),   # and 8 from the traps
    ({}, 0, (False, 0)),
    (PLENTY, 63, (True, None)),
    (PLENTY, 0, (True, None))])
def test_the_days_the_store_has_at_tonights_burn_less_what_comes_in(made: Catalogue, states: dict[Name, Value], oil: int,
                                                                    said: tuple[bool, int | None]) -> None:
    assert told_by(made, oil, states) == said


def test_no_save_hears_a_number_of_days_while_the_oil_holds(made: Catalogue) -> None:
    seen: set[str] = set()
    for watch, cold, far, on_road in product((None, "denis"), (None, "carry", "beacon", "lodge"), ("lit", "dark"), (True, False)):
        states: dict[Name, Value] = {(Fact.STATE, "o_cold"): cold, (Fact.STATE, "far_lamps"): far, (Fact.STATE, "oil_holds"): True,
                                     (Fact.STATE, "on_road"): on_road}
        if watch:
            states[(Fact.STATE, "watch_by")] = watch
        picked = versions(made, "eighth_cairn", facts_of(made, states))
        seen |= {line.id for line in picked}
        assert not [line.id for line in picked if "{n}" in line.text], states
    assert {"eighth_cairn.3b.holds", "eighth_cairn.3e.holds", "eighth_cairn.3e.carter.holds"} <= seen
