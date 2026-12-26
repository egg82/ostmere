"""A lamp that the working feeds burns none of the town's oil (EN58), over a whole night and at the night's own cost."""
import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.facts import KeptFacts
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.stores import amount_in
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import units
from tests.economy.towns import Told, holding

FAT = StoreId("fat")
DAY = 86_400
LIT: dict[str, dict[Name, Value]] = {"camp_lamps": {(Fact.STATE, "camp_lit"): True}, "gate_lamps": {(Fact.SEEN, "B34"): True}}


def burned(made: Catalogue, lamps: str, season: str, lit: bool, fed: bool) -> int:
    """Whole fat gone in a day and a night, with the lamps first on the list or on none."""
    says: dict[str, Value] = {"o_hand": "lamp", "anchor_at": "gallery", "season": season, "chain_can": True, "chain_way": "old", "feeds": 0,
                              "fifth_at": "first", "fifth_can": fed, "fifth_is": lamps if fed else None}
    facts: dict[Name, Value] = {(Fact.OPENED, str(s.id)): True for s in made.stretches}
    facts |= {(Fact.SEEN, "working_stands"): True, (Fact.SEEN, "spare"): True} | {(Fact.STATE, n): v for n, v in says.items()}
    loop = Loop(holding(fat=100), made, KeptFacts({}, {}, Told(facts | (LIT[lamps] if lit else {}))))
    while loop.run(DAY) is not None or loop.economy.time < DAY:
        pass
    return 100 - amount_in(loop.economy, FAT) // units(1)


@pytest.mark.parametrize(("lamps", "season", "costs", "less"),
                         [("camp_lamps", "clear", 12, 0), ("camp_lamps", "still", 24, 12), ("gate_lamps", "clear", 6, 0)])
def test_a_fed_lamp_burns_none_of_the_towns_oil(made: Catalogue, lamps: str, season: str, costs: int, less: int) -> None:
    """`less` is what the galleries' lamps no longer save once these, ahead of them, leave them only their lesser need (779)."""
    dark = burned(made, lamps, season, False, False)
    assert burned(made, lamps, season, True, False) - dark == costs
    assert burned(made, lamps, season, True, True) == dark + less
