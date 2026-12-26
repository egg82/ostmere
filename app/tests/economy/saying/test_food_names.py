"""What is in the pot, what the cellar's sacks have given, what is in the cold store, and what each end of the working's list would bring
the sick's thing (III-7 gap 32)."""
from collections.abc import Mapping
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Value
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.saying.sums import Answer, NoNumber
from ashfall_app.design.sum_language import Ref
from ashfall_app.economy.saying.numbers import TownNumbers
from ashfall_app.engine.core.units import units
from ashfall_app.game.api import new_save
from tests.economy.saying.asking import asked, said, stocked, tallied
from tests.economy.towns import holding
from tests.economy.working import chain_sums


def test_the_pot_holds_its_whole_meals(made: Catalogue) -> None:
    save = new_save(made, 7, 20 * 3600)
    assert asked(stocked(save, meals=31), made, "pot_portions") == 31
    empty = stocked(save, meals=0)
    assert asked(empty, made, "pot_portions") == 0
    assert said(empty, made, "pot_bare.3.v3").startswith("That's no portions")


def test_the_hoard_drawn_is_what_the_rate_has_moved(made: Catalogue) -> None:
    """Six sacks of 48 are 288, so 96 drawn leave four on the shelf, and none drawn leave six."""
    save = new_save(made, 7, 20 * 3600)
    assert asked(save, made, "hoard_drawn") == 0 and "six of them" in said(save, made, "six_sacks.1")
    drawn = tallied(save, **{"pool:iii-7/r_hoard_draw": units(96)})
    assert asked(drawn, made, "hoard_drawn") == 96 and "four of them" in said(drawn, made, "six_sacks.1")


def test_the_cold_store_before_the_loss_is_the_meat_as_the_scene_starts(made: Catalogue) -> None:
    save = new_save(made, 7, 20 * 3600)
    full = stocked(save, meat=12)
    assert asked(full, made, "meat_sides_before") == 12
    assert said(full, made, "cold_gone.2") == "That's six sides of meat. There were twelve."
    assert said(stocked(save, meat=0), made, "cold_gone.2").endswith("There were none.")


STILL: Mapping[str, Value] = {"season": "still", "thin_still": True}


def told(made: Catalogue, *things: str) -> KeptFacts:
    """With the list's settings among the facts, as a save keeps what the player has set."""
    order = chain_sums.told(made, things, STILL)[1]
    return chain_sums.told(made, things, {**STILL, **order})[0]


def named(made: Catalogue, facts: KeptFacts, name: str) -> Answer:
    """The town that `test_feeding` asks the same of, so that the list is the sheet's own."""
    town = TownNumbers(holding(), made, facts)
    town.at = replace(town.at, town=replace(town.at.town, facts=facts))
    return town(Ref("game", (name,), f"game:{name}"))


@pytest.mark.parametrize(("name", "word"), [("lesser_fed", "nothing"), ("short_if_sick_first", "the floor stones get nothing")])
def test_each_end_of_the_list_is_said_of_the_sicks_thing(made: Catalogue, name: str, word: str) -> None:
    """The sheet's table for a thin Still with no feed: last, the sick's stones are cold. First, they are whole, the forge has its
    lesser need, and the wall and then the floor are cold."""
    assert named(made, told(made, "forge", "wall", "floor", "stones"), name) == word


def test_a_list_without_the_sick_says_nothing_of_what_they_get(made: Catalogue) -> None:
    with pytest.raises(NoNumber):
        named(made, told(made, "forge", "wall", "floor"), "lesser_fed")
