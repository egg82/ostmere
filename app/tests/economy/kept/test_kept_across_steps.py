"""What one step of the game has worked out and the next asks again is not made twice, and is made again as soon as anything it reads differs."""
from dataclasses import replace
from fractions import Fraction
from typing import Any

import pytest

from ashfall_app.design.conditions import Fact
from ashfall_app.design.effects import On
from ashfall_app.design.ids import BeatId, StateId
from ashfall_app.economy import loop
from ashfall_app.economy.settling import tables
from ashfall_app.economy.settling.balance import table
from ashfall_app.economy.shares import Held, Use, Worker
from ashfall_app.economy.stores import Town
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.game import api, joint
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save, decode, encode
from ashfall_app.story.reading import READ, StorySource
from ashfall_app.story.state import Finish, Since, Story
from tests.economy.small import begun, rate, small
from tests.economy.towns import holding
from tests.game.joined import book, job, start

WOOD = StoreId("dry_wood")
MADE = book(job("walk", 6))


def asked(n: int, held: Held = Held()) -> tuple[tuple[Use, ...], tuple[Worker, ...], dict[StoreId, Held], dict[CardId, Fraction]]:
    return (Use(CardId("cut"), (), ((WOOD, Fraction(n)),), worked=False),), (), {WOOD: held}, {}


@pytest.fixture
def made(monkeypatch: pytest.MonkeyPatch) -> list[object]:
    """Every table that is worked out from here on, with nothing kept from before."""
    out = list[object]()

    def counted(*given: Any) -> Any:
        out.append(given)
        return table(*given)
    monkeypatch.setattr(tables, "_last", ())
    monkeypatch.setattr(tables, "table", counted)
    return out


def test_a_second_loop_over_the_same_town_settles_nothing_again(made: list[object]) -> None:
    town = small(rate("fire", On.NEED, "dry_wood", 1))
    first = begun(holding(dry_wood=9), town).now().table
    assert made
    made.clear()
    assert begun(holding(dry_wood=9), town).now().table == first and not made


def test_each_town_gets_its_own_table_however_many_were_asked_for_between(made: list[object]) -> None:
    towns = [asked(n, held) for n in range(1, 20) for held in (Held(), Held(full=True))]
    for town in (*towns, *reversed(towns)):
        assert tables.settled_by(town) == table(*town)
    assert len(made) < 2 * len(towns)


def measured(save: Save) -> object:
    return joint.working(save, MADE, Seam()).rest


def test_a_finish_that_waits_to_be_told_measures_nothing_again() -> None:
    save = start(MADE)
    before = measured(save)
    owing = replace(save, story=replace(save.story, owed=(Finish(CardId("walk"), 1, None, 0),)))
    assert measured(owing) is before


@pytest.mark.parametrize(("part", "value"), [("states", {StateId("dark"): True}), ("fixed", {StateId("dark"): True}), ("seen", {BeatId("one"): Since(0, 1)}),
                                             ("since", {"walk": Since(0, 1)})])
def test_a_story_that_answers_a_fact_otherwise_is_measured_again(part: str, value: Any) -> None:
    save = start(MADE)
    before = measured(save)
    assert measured(replace(save, story=replace(save.story, **{part: value}))) is not before


class Watched:
    """A story that writes down which of its parts are looked at."""

    def __init__(self, story: Story) -> None:
        self.story, self.looked = story, set[str]()

    def __getattr__(self, part: str) -> object:
        self.looked.add(part)
        return getattr(self.story, part)


def test_no_fact_is_read_from_a_part_of_the_story_that_a_measure_is_not_kept_by() -> None:
    save = start(MADE)
    watched: Any = Watched(replace(save.story, seen={BeatId("walk"): Since(0, 1)}))
    source = StorySource(watched, MADE, Since(3, 3), joint.working(save, MADE, Seam()).rest)
    for name in ("season", "walk", "nobody"):
        for fact in Fact:
            if fact is not Fact.WAITS:
                source.value((fact, name))
    assert watched.looked == set(READ)


def test_a_request_seconds_after_the_last_settles_nothing_anew(monkeypatch: pytest.MonkeyPatch) -> None:
    """Each request reads its save from the database, so nothing in it is the object that the last one had."""
    worked, asked_for = list[int](), loop.running_now

    def counted(town: Town, workers: tuple[Worker, ...]) -> tuple[Use, ...]:
        worked.append(town.economy.time)
        return asked_for(town, workers)
    monkeypatch.setattr(loop, "running_now", counted)
    save = api.visit(start(MADE), MADE, 100, True).save
    for now in (103, 106):
        save = api.visit(decode(encode(save)), MADE, now, False).save
    assert worked
    worked.clear()
    save = api.visit(decode(encode(save)), MADE, 109, False).save
    assert save.economy.time == 109 and not worked


def test_facts_that_tell_0_from_false_are_not_each_others() -> None:
    def said(value: int | bool) -> object:
        save = start(MADE)
        save = replace(save, story=replace(save.story, states={**save.story.states, StateId("told"): value}))
        return joint.facts_of(save, MADE, Seam()).value((Fact.STATE, "told"))
    assert [type(said(value)) for value in (0, False, 0)] == [int, bool, int]


def test_a_copy_of_the_loops_facts_leaves_them_as_they_were() -> None:
    kept = begun(holding(dry_wood=9), small(rate("fire", On.NEED, "dry_wood", 1))).live
    name, stands = (Fact.STAGE, "walk"), kept.stands
    was, other = kept.value(name), kept.copy()
    assert other.stands is stands
    other.stood((CardId("walk"),))
    assert (other.value(name), kept.value(name)) == (1, was) and was != 1 and kept.stands is stands is not other.stands
