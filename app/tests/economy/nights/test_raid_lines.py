"""On the real sheets, a raid that took something in the larder or the yard always finds a line that tells of it (EN68, EN160)."""
from collections.abc import Callable, Mapping
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.economy.limits.raiders import is_most
from ashfall_app.economy.nights.places import LEGS, Leg, full, set_to, worth
from ashfall_app.economy.state import GAP, Economy
from ashfall_app.economy.steps import measure, town
from ashfall_app.story.talk import of_a_raid
from tests.economy.towns import facts_of, holding

LARDER, YARD, WOOD = (next(leg for leg in LEGS if leg.place == place) for place in ("larder", GAP, "wood"))
ROAD: Mapping[Name, Value] = {(Fact.SEEN, "raid_2"): True}
Y8: Mapping[Name, Value] = {(Fact.SEEN, "Y8"): True}
HALF: Mapping[Name, Value] = {**Y8, (Fact.DONE, "carry_half"): True}
BURNED: Mapping[Name, Value] = {**HALF, (Fact.OPENED, "ii-6"): True, (Fact.STATE, "larder_burned"): True}
OPEN: Mapping[Name, Value] = {(Fact.SEEN, "F1"): True}
HEDGE: Mapping[Name, Value] = {**OPEN, (Fact.DONE, "wall_hedge"): True}
STAKES: Mapping[Name, Value] = {**OPEN, (Fact.DONE, "wall_stakes"): True}
STONE: Mapping[Name, Value] = {**OPEN, (Fact.DONE, "wall_stone"): True}
CASES: Mapping[str, tuple[Leg, Mapping[Name, Value], Mapping[Name, Value]]] = {
    "larder": (LARDER, Y8, Y8), "larder, half out": (LARDER, HALF, HALF), "larder, half out by the visit": (LARDER, Y8, HALF),
    "larder, burned": (LARDER, BURNED, BURNED), "larder, burned by the visit": (LARDER, HALF, BURNED),
    "larder, finished by the visit": (LARDER, BURNED, {**BURNED, (Fact.STATE, "larder_kind"): "iron", (Fact.DONE, "latches"): True}),
    "yard": (YARD, OPEN, OPEN), "yard, hedge": (YARD, HEDGE, HEDGE), "yard, hedge by the visit": (YARD, OPEN, HEDGE),
    "yard, stakes by the visit": (YARD, OPEN, STAKES), "yard, wall by the visit": (YARD, OPEN, STONE),
}
"""Where it came, how the town was then, and how it is at the visit that would tell of it."""


def untold(made: Catalogue, leg: Leg, facts: Mapping[Name, Value]) -> Economy | None:
    """A raid there that took something, and nobody has heard of. None where none can come, or it would find no way in."""
    economy = holding(meals=900, charcoal=900)
    now = town(economy, made, facts_of(made, facts))
    if not worth(now, leg) or leg == LARDER and not set_to(now, is_most, leg):
        return None
    return replace(economy, raids=replace(economy.raids, untold=((leg.place, *next(iter(full(now, leg).items()))),)))


def test_the_house_first_lets_a_raid_on_the_line_take_twelve_loads_more_and_one_on_the_larder_none(made: Catalogue) -> None:
    opened: Mapping[Name, Value] = {**{(Fact.OPENED, s.id): True for s in made.stretches}, **ROAD}
    taken = dict[str, list[int]]()
    for first in ("", "house"):
        facts = facts_of(made, {**opened, **({(Fact.STATE, "loads_first"): first} if first else {})})
        now = town(holding(meals=900, charwood=900), made, facts)
        taken[first] = [sum(full(now, leg).values()) for leg in (WOOD, LARDER)]
    assert [b - a for a, b in zip(taken[""], taken["house"], strict=True)] == [12, 0]


type Raided = Callable[[Leg, Mapping[Name, Value]], Economy | None]


@pytest.fixture(scope="module")
def raided_in(made: Catalogue) -> Raided:
    """`untold`, reckoned once for the cases that begin with the same town."""
    kept = dict[tuple[str, frozenset[tuple[Name, Value]]], Economy | None]()

    def of(leg: Leg, facts: Mapping[Name, Value]) -> Economy | None:
        key = str(leg.place), frozenset(facts.items())
        if key not in kept:
            kept[key] = untold(made, leg, facts)
        return kept[key]
    return of


@pytest.mark.parametrize("season", ["still", "drift", "clear"])
@pytest.mark.parametrize("case", CASES)
def test_one_that_took_something_there_is_told_in_each_stretch_that_it_can_come_in(made: Catalogue, raided_in: Raided, case: str, season: str) -> None:
    leg, then, visit = CASES[case]
    came = 0
    for n in range(len(made.stretches)):
        opened: Mapping[Name, Value] = {**{(Fact.OPENED, s.id): True for s in made.stretches[:n + 1]}, **ROAD, (Fact.STATE, "season"): season}
        if raided := raided_in(leg, {**opened, **then}):
            came += 1
            took = measure(raided, made, facts_of(made, {**opened, **visit}))
            facts = facts_of(made, {**opened, **visit, **{(Fact.STATE, name): value for name, value in took.items()}})
            assert of_a_raid(made, facts), f"{made.stretches[n].id} in the {season}"
    assert came > 20
