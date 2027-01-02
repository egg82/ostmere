"""The order waits for the next light, and a feed is paid for as it is added and at each dawn (EN113, EN114)."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import StateId
from ashfall_app.design.parts.worked_out import OF_THE_ORDER, OF_THE_WORKING
from ashfall_app.economy.working.chain import FED, SETTINGS
from ashfall_app.economy.working.feeding import by_the_order, gets, working
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import dawn
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import units
from tests.economy.working import chain_sums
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


def read(town: Town, name: str, fact: Fact = Fact.STATE) -> object:
    loop = town.loop()
    loop.now()
    return loop.live.value((fact, name))


def test_all_that_reads_the_feeds_gets_those_that_were_paid_for(made: Catalogue) -> None:
    """The setting's own control reads what the player left it at."""
    town = Town(made, 5)
    town.light()
    town.set(feeds=3)
    assert (read(town, "feeds"), read(town, "feeds", Fact.SET)) == (1, 3)
    town.set(feeds=0)
    assert (read(town, "feeds"), read(town, "feeds", Fact.SET)) == (1, 0), "one taken off runs until the next dawn"


def test_what_the_sheets_rule_from_the_order_goes_by_the_one_in_force(made: Catalogue) -> None:
    town = Town(made, 0)
    town.light()
    town.set(chain_way="new")
    assert (read(town, "chain_is"), read(town, "chain_way")) == ("forge_wall", "new")
    town.light()
    assert read(town, "chain_is") == "wall_forge"


def test_every_rule_that_reads_where_a_thing_is_put_is_worked_out_in_force(made: Catalogue) -> None:
    reads = {s.id: {name for case in s.rule for fact, name in case.when.reads if fact is Fact.STATE} for s in made.states.values() if s.rule}
    ruled = {state for state, names in reads.items() if names & set(SETTINGS)}
    assert len(ruled) >= 10
    assert ruled <= OF_THE_ORDER | OF_THE_WORKING
    assert all(reads[state] & (set(SETTINGS) | OF_THE_ORDER) for state in OF_THE_ORDER)


def test_the_order_can_be_asked_for_the_other_way_round(made: Catalogue) -> None:
    """III-7 gap 32: what each end of the list would bring, before either is chosen."""
    facts, order = chain_sums.told(made, ("forge", "wall", "floor", "stones"), {"season": "still", "thin_still": True})
    at, last = replace(Loop(holding(), made, facts).now().town, facts=facts), StateId("fourth_at")
    seen = {end: (gets(at, StateId("fed_sick"), {**order, last: end}), by_the_order(at, StateId("went_cold"), {**order, last: end})) for end in ("last", "first")}
    assert seen["first"][0] == "whole" and seen["first"] != seen["last"]
    chain = working(at, {**order, last: "first"})
    assert chain is not None
    assert seen["first"][1] == [f.thing for f in chain.fed if f.gets.value == "cold"][-1]


def test_one_step_is_many(made: Catalogue) -> None:
    """Over a dawn, with a changed order, feeds that can't all be paid for, ore that comes in all day, and lamps that save
    oil by the hour for what they get, so that when a feed counts is seen."""
    def played(steps: int) -> Economy:
        town = Town(made, 2, pair_at="camp", o_hand="lamp", anchor_at="gallery", season="clear", lists_on=True)
        town.set(chain_way="new", feeds=3)
        for n in range(1, steps):
            town.go(DAY * n // steps)
        town.light()
        return town.economy
    assert played(1) == played(3)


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


def test_each_keeper_at_work_takes_one_off_what_the_working_gives_and_never_below_none(made: Catalogue) -> None:
    def moves(**says: Value) -> Fraction:
        chain = working(Town(made, 0, keepers_way="work", **says).loop().now().town)
        assert chain is not None
        return chain.moves

    assert [moves(keepers_out=0) - moves(keepers_out=n) for n in (0, 1, 6)] == [0, 1, 6]
    assert moves(keepers_out=6, seam="held", anchor_at="post") == 0
