"""What the first working moves and takes, and what each end of its list would bring the sick's thing (III-7 gap 32)."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Value
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.ids import EffectId
from ashfall_app.design.saying.sums import Answer, NoNumber
from ashfall_app.design.sum_language import Ref
from ashfall_app.economy.saying.numbers import TownNumbers
from tests.economy.towns import holding
from tests.economy.working import chain_sums


STILL: Mapping[str, Value] = {"season": "still", "thin_still": True}


def told(made: Catalogue, *things: str, more: Mapping[str, Value] = STILL) -> KeptFacts:
    """With the list's settings among the facts, as a save keeps what the player has set."""
    order = chain_sums.told(made, things, more)[1]
    return chain_sums.told(made, things, {**order, **more})[0]


def named(made: Catalogue, facts: KeptFacts, name: str, feeds: int = 0) -> Answer:
    """The town that `test_feeding` asks the same of, so that the list is the sheet's own."""
    economy = holding()
    town = TownNumbers(replace(economy, orders=replace(economy.orders, feeds_paid=feeds)), made, facts)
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


@pytest.mark.parametrize(("thin", "feeds", "moves"), [(False, 0, 12), (False, 1, 16), (True, 0, 9)])
def test_the_working_moves_what_its_feeds_and_the_thin_still_say(made: Catalogue, thin: bool, feeds: int, moves: int) -> None:
    """Twelve unfed, four more for the first feed, and three quarters of it in a thin Still."""
    facts = told(made, "forge", "wall", more={"season": "still", "thin_still": thin})
    assert named(made, facts, "working_moves", feeds) == moves


def test_the_thing_the_working_stands_at_takes_its_need_and_no_other_things(made: Catalogue) -> None:
    """The forge takes ten of a Still's twelve. The wall on the list after it isn't counted."""
    assert named(made, told(made, "forge", "wall", more={"season": "still"}), "working_takes") == 10
    still = EffectId("iii-4/r_moves")
    dead = replace(made, effects={**made.effects, still: replace(made.effects[still], amount=Fraction(0))})
    assert named(dead, told(dead, "forge", "wall", more={"season": "still"}), "working_takes") == 0
