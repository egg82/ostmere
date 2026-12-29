"""The raids on the closed gate (i-4/r_raid_nights, r_raid, r_raid_john, r_raid_bare, r_lamps, r_raid_hut_pelt; EN68, EN69, ruling 599)."""
from collections.abc import Mapping, Set
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.ids import EffectId, PlaceId
from ashfall_app.economy.state import Economy
from ashfall_app.economy.steps import Dawn, RaidsTold, apply, dawn, town
from ashfall_app.economy.stores import acts, put
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import units
from tests.economy.small import there
from tests.economy.towns import facts_of, holding

DAY = 86_400
STRIPS, PELTS = "smoked_strips", "pelts"
GATE: Mapping[Name, Value] = {
    (Fact.OPENED, "i-4"): True, (Fact.STATE, "season"): "drift", (Fact.STATE, "sides_up"): "3", (Fact.DONE, "wall_gate"): True,
    (Fact.DONE, "wall_gap"): True, (Fact.DONE, "wall_stream"): True, (Fact.DONE, "wall_ridge"): True, (Fact.SEEN, "B7"): True,
    (Fact.STATE, "spear_with"): "martin", (Fact.STATE, "martin_is"): "town", (Fact.STATE, "john_is"): "town"}
JOHN: Mapping[Name, Value] = {(Fact.STATE, "spear_with"): "john"}
BARE: Mapping[Name, Value] = {(Fact.STATE, "martin_is"): "hurt", (Fact.STATE, "john_is"): "hurt"}
LAMPS: Mapping[Name, Value] = {(Fact.STATE, "fat_way"): "lamps", (Fact.DONE, "tallow_lamps"): True}
HUNG: Mapping[Name, Value] = {(Fact.STATE, "cellar_for"): "cold", (Fact.SEEN, "B12"): True, (Fact.STATE, "family_sleeps"): "hut", (Fact.DONE, "hut_pelts"): True}


def nights(made: Catalogue, economy: Economy, count: int, more: Mapping[Name, Value] | None = None, seen: int = 99,
           visited: Set[int] = frozenset()) -> list[Economy]:
    """The town at each of the next dawns, with nothing else going on. The first `seen` are within a week of a visit, and those in
    `visited` end a day that somebody looked in on."""
    out, facts = list[Economy](), facts_of(made, {**GATE, **(more or {})})
    for night in range(count):
        time = economy.time + DAY
        stores = {s: put(seg.start_value, time) for s, seg in economy.stores.items()}
        due = frozenset(({Dawn.SEEN_WEEK} if night < seen else set[Dawn]()) | ({Dawn.VISITED} if night in visited else set[Dawn]()))
        economy = dawn(replace(economy, time=time, stores=stores), made, facts, due, 1).economy
        out.append(economy)
    return out


def held(economies: list[Economy], store: str = STRIPS) -> list[int]:
    return [int(there(e, store)) for e in economies]


@pytest.mark.parametrize("visited", [set[int](), {2, 5}, set(range(8))])
def test_a_raid_comes_every_second_night_after_the_dawn_that_finds_the_gate_hung(made: Catalogue, visited: Set[int]) -> None:
    assert held(nights(made, holding(smoked_strips=30), 8, visited=visited)) == [30, 30, 24, 24, 18, 18, 12, 12]


@pytest.mark.parametrize(("more", "left"), [({}, 24), (JOHN, 16), (BARE, 18), (LAMPS, 27), ({**JOHN, **LAMPS}, 23), ({**BARE, **LAMPS}, 24)])
def test_it_takes_what_the_guard_and_the_lamps_leave_it(made: Catalogue, more: Mapping[Name, Value], left: int) -> None:
    assert held(nights(made, holding(smoked_strips=30, fat=20), 4, more))[-1] == left


@pytest.mark.parametrize(("more", "left"), [(JOHN, 0), ({**JOHN, **LAMPS}, 1)])
def test_it_takes_no_more_than_hangs_there_once_the_lamps_have_had_their_share(made: Catalogue, more: Mapping[Name, Value], left: int) -> None:
    assert held(nights(made, holding(smoked_strips=8, fat=20), 4, more))[-1] == left


@pytest.mark.parametrize(("spear", "raids"), [("davy", 6), ("edith", 4)])
def test_whoever_stands_the_gate_brings_one_raid_more_or_fewer_in_a_drift(made: Catalogue, spear: str, raids: int) -> None:
    """Five come in these nights as a rule, and the one that differs is among the first four."""
    more = {(Fact.OPENED, "ii-5"): True, (Fact.STATE, "spear_with"): spear, (Fact.STATE, "davy_is"): "town"}
    assert len(nights(made, holding(smoked_strips=200), 12, more)[-1].raids.untold) == raids


def test_none_comes_past_a_week_unseen_and_the_count_goes_on_from_the_return(made: Catalogue) -> None:
    away = nights(made, holding(smoked_strips=30), 20, seen=6)
    assert held(away) == [30, 30, 24, 24, *[18] * 16]
    assert held(nights(made, away[-1], 2)) == [12, 12]


def test_the_wolves_by_night_stop_when_the_raids_begin(made: Catalogue) -> None:
    rack = made.effects[EffectId("i-3/r_pack_rack")]
    open_side = {**GATE, (Fact.DONE, "wall_ridge"): False, (Fact.OPENED, "i-3"): True}
    assert [acts(town(holding(), made, facts_of(made, facts)), rack) for facts in (open_side, GATE)] == [True, False]


def test_what_was_taken_waits_to_be_told_and_is_told_once(made: Catalogue) -> None:
    after = nights(made, holding(smoked_strips=8), 10)[-1]
    assert after.raids.untold == tuple((PlaceId("town"), StoreId(STRIPS), units(n)) for n in (6, 2))
    assert after.raids.last == 5 * DAY
    told = [apply(after, made, facts_of(made, GATE), (RaidsTold(n),)).economy.raids.untold for n in (1, 2)]
    assert told == [after.raids.untold[1:], ()]


def took(economy: Economy) -> bool:
    return "raid_took_pelts" in economy.tallies


@pytest.mark.parametrize("pelts", [0, 2])
def test_a_bare_rack_costs_the_hut_a_pelt_and_the_store_one_if_it_has_one(made: Catalogue, pelts: int) -> None:
    after = nights(made, holding(meat=20, pelts=pelts), 4, HUNG)
    assert [took(e) for e in after] == [False, False, True, True]
    assert (there(after[-1], PELTS), there(after[-1], "meat"), after[-1].raids.untold) == (max(0, pelts - 1), 20, ())


@pytest.mark.parametrize(("visited", "stands"), [({0}, 1), ({1}, 2), (set[int](), 4)])
def test_it_stands_through_the_next_visit_and_at_least_to_the_next_dawn(made: Catalogue, visited: Set[int], stands: int) -> None:
    raided = nights(made, holding(meat=20, pelts=5), 3, HUNG)
    after = nights(made, raided[-1], 3, {**HUNG, (Fact.STATE, "season"): "clear"}, visited=visited)
    assert [took(e) for e in raided] == [False, False, True] and 1 + sum(took(e) for e in after) == stands


def test_a_raid_that_finds_strips_takes_no_pelt_while_the_last_ones_still_stands(made: Catalogue) -> None:
    first = nights(made, holding(meat=20, pelts=5), 4, HUNG)[-1]
    filled = replace(first, stores={**first.stores, StoreId(STRIPS): holding(first.time, smoked_strips=9).stores[StoreId(STRIPS)]})
    after = nights(made, filled, 2, HUNG)[-1]
    assert (took(after), there(after, PELTS), there(after, STRIPS)) == (True, 4, 3)


@pytest.mark.parametrize("but", [{(Fact.STATE, "cellar_for"): "roots"}, {(Fact.STATE, "family_sleeps"): "warm"},
                                 {(Fact.DONE, "hut_pelts"): False}])
def test_no_pelt_goes_without_all_that_it_takes(made: Catalogue, but: Mapping[Name, Value]) -> None:
    after = nights(made, holding(meat=20, pelts=2), 4, {**HUNG, **but})[-1]
    assert (took(after), there(after, PELTS)) == (False, 2)
