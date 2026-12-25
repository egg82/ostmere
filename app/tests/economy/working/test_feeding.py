"""The order waits for the next light, and a feed is paid for as it is added and at each dawn (EN113, EN114)."""
from collections.abc import Mapping
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import StateId
from ashfall_app.design.parts.worked_out import OF_THE_WORKING
from ashfall_app.economy.working.chain import FED
from ashfall_app.economy.working.feeding import working
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import dawn
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import units
from tests.economy.working.test_chain import written
from tests.economy.towns import facts_of, holding

RUDDLE = StoreId("ruddle")
DAY = 86_400
STILL: Mapping[str, Value] = {"o_hand": "ember", "anchor_at": "forge", "season": "still", "chain_way": "old", "feeds": 0}
"""Ten for the forge and four for the wall, of twelve: the wall gets its lesser need, and with a feed all of it."""


def told(made: Catalogue, **says: Value) -> dict[Name, Value]:
    given: dict[Name, Value] = {(Fact.OPENED, str(s.id)): True for s in made.stretches}
    return given | {(Fact.SEEN, "working_stands"): True, (Fact.SEEN, "spare"): True} | {
        (Fact.STATE, name): value for name, value in {**STILL, **says}.items()}


class Town:
    """A save that is told what the player sets, and looked at as the game looks at one: a loop for each stretch of time."""

    def __init__(self, made: Catalogue, ruddle: int, **says: Value) -> None:
        self.made, self.says = made, dict(says)
        self.economy = holding(ruddle=ruddle)
        self.go(0)

    def loop(self) -> Loop:
        return Loop(self.economy, self.made, facts_of(self.made, told(self.made, **self.says)))

    def set(self, **says: Value) -> None:
        self.says |= says
        self.go(self.economy.time)

    def go(self, to: int) -> None:
        loop = self.loop()
        while loop.run(to) is not None or loop.economy.time < to:
            pass
        self.economy = loop.economy

    def light(self) -> None:
        self.go((self.economy.time // DAY + 1) * DAY)
        self.economy = dawn(self.economy, self.made, facts_of(self.made, told(self.made, **self.says)), frozenset(), 1).economy

    def gets(self) -> str:
        return written(working(self.loop().now().town))

    def ore(self) -> int:
        return self.economy.stores[RUDDLE].start_value // units(1)


def listed(town: Town) -> list[str]:
    chain = working(town.loop().now().town)
    assert chain is not None
    return [f.thing for f in chain.fed]


def test_a_new_order_waits_for_the_next_light_and_a_feed_does_not(made: Catalogue) -> None:
    town = Town(made, 100)
    town.light()
    assert (listed(town), town.gets()) == (["forge", "wall"], "Wl")
    town.set(chain_way="new", feeds=1)
    assert (listed(town), town.gets()) == (["forge", "wall"], "WW")
    town.light()
    assert (listed(town), town.gets()) == (["wall", "forge"], "WW")


def test_the_anchors_place_and_the_season_act_at_once(made: Catalogue) -> None:
    town = Town(made, 0)
    town.light()
    town.set(season="drift")
    assert town.gets() == "lW"
    town.set(anchor_at="gallery", o_hand="lamp")
    assert listed(town) == ["gallery", "yard"]


def test_a_feed_is_paid_for_as_it_is_added_and_again_at_each_dawn(made: Catalogue) -> None:
    town = Town(made, 100)
    town.light()
    town.set(feeds=2)
    assert town.ore() == 94
    town.set(feeds=1)
    assert (town.ore(), town.economy.orders.feeds_paid) == (94, 2), "one taken off runs until the next dawn"
    town.set(feeds=2)
    assert town.ore() == 94, "it was paid for today"
    town.set(feeds=1)
    town.light()
    assert (town.ore(), town.economy.orders.feeds_paid) == (91, 1)


def test_only_the_feeds_that_were_paid_for_count_and_the_setting_stays(made: Catalogue) -> None:
    town = Town(made, 5)
    town.light()
    town.set(feeds=3)
    assert (town.ore(), town.economy.orders.feeds_paid, town.gets()) == (2, 1, "WW")
    town.light()
    assert (town.ore(), town.economy.orders.feeds_paid, town.gets()) == (2, 0, "Wl")
    town.economy = replace(town.economy, stores=holding(town.economy.time, ruddle=3).stores)
    town.go(town.economy.time + DAY // 4)
    assert town.ore() == 3, "ore that comes in later in the day waits for the dawn"
    town.light()
    assert (town.ore(), town.economy.orders.feeds_paid) == (0, 1)


def test_the_counts_say_what_each_thing_gets(made: Catalogue) -> None:
    assert FED.keys() == OF_THE_WORKING
    town = Town(made, 0)
    town.light()
    loop = town.loop()
    loop.now()
    assert {name: loop.live.counts[name] for name in FED if loop.live.counts[name] is not None} == {
        "fed_forge": "whole", "fed_wall": "lesser"}


def test_one_step_is_many(made: Catalogue) -> None:
    """Over a dawn, with a changed order and feeds that can't all be paid for."""
    def played(steps: int) -> list[Economy]:
        town, out = Town(made, 8), list[Economy]()
        for says in ({}, {"chain_way": "new", "feeds": 3}, {"feeds": 1}, {}):
            town.set(**says)
            begun = town.economy.time
            for n in range(1, steps):
                town.go(begun + DAY * n // steps)
            town.light()
            out.append(town.economy)
        return out
    assert played(1) == played(7)


@pytest.mark.parametrize(("way", "feeds"), [("new", 0), ("old", 1)])
def test_a_town_isnt_settled_as_one_with_another_order_or_other_feeds(made: Catalogue, way: str, feeds: int) -> None:
    town = Town(made, 0)
    town.light()
    loop = town.loop()
    loop.run(loop.economy.time + 3600)
    known = loop.settled.known[0]
    now = known.raw
    assert known.like(now)
    placed = {**(now.orders.placed or {}), StateId("chain_way"): way}
    assert not known.like(replace(now, orders=replace(now.orders, placed=placed, feeds_paid=feeds)))
