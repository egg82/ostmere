"""A card that hands other than the town's put up (iii-8/r_camp_theirs): it would never stand, and nothing would say so."""
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact
from ashfall_app.economy.steps import dawn
from ashfall_app.engine.core.ids import CardId
from tests.economy.towns import facts_of, holding

CAMP = CardId("camp")


def test_a_stage_a_day_until_it_stands_and_none_of_it_the_towns(made: Catalogue) -> None:
    theirs = facts_of(made, {(Fact.OPENED, "iii-8"): True, (Fact.STATE, "pair_at"): "camp"})
    start = holding(timber=900, stones=600)
    economy, stages = start, list[int]()
    for _ in range(9):
        economy = dawn(economy, made, theirs, frozenset(), 1).economy
        stages.append(economy.cards[CAMP].stage)
    assert stages == [1, 2, 3, 4, 5, 6, 7, 8, 8] and economy.stores == start.stores
