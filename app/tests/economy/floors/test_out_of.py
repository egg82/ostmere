"""`out_of` on a standing card (format.md): the count that the first thing it makes is carried out of, one for one."""
import json
from dataclasses import replace
from typing import Any

import pytest
from tests.design.design_sheets import files
from tests.economy.small import DAY, OPEN, begun, line, small, there, through
from tests.economy.towns import holding

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.build import compile_found
from ashfall_app.design.conditions import ALWAYS, Case, Fact
from ashfall_app.design.parse import parse
from ashfall_app.design.parts.counted import Heap
from ashfall_app.economy.hands import mixes
from ashfall_app.engine.core.ids import StoreId


def test_what_is_brought_comes_out_of_the_count_and_nothing_else_does() -> None:
    card = line("haul", {"thing": 12, "extra": 2})
    assert card.standing
    carried = replace(card, standing=replace(card.standing, out_of=StoreId("mound")))
    made = replace(small(cards=(carried,), stores=("thing", "extra")), heaps={StoreId("mound"): Heap(100, StoreId("thing"))})
    loop = begun(holding(thing=0, extra=0, mound=100), made, hands={"haul": 1})
    through(loop, DAY)
    held, left = there(loop.economy, "thing"), there(loop.economy, "mound")
    assert held and held + left == 100, "one for one, and what a full store has no room for stays in the count"


def compiled_with(out_of: str) -> tuple[str, ...]:
    path = "i-1/play.jsonl"
    rows: list[dict[str, Any]] = [json.loads(text) for text in files()[path].splitlines() if text.strip()]
    for row in rows:
        if row["id"] == "scavenge":
            row["out_of"] = out_of
    return compile_found(files() | {path: "\n".join(map(json.dumps, rows))})[1]


@pytest.fixture
def refused(request: pytest.FixtureRequest) -> tuple[str, tuple[str, ...]]:
    """A name and what the compile says of it, compiled before the test is timed."""
    return request.param, compiled_with(request.param)


@pytest.mark.parametrize("refused", ["no_such", "season"], indirect=True)
def test_the_compile_refuses_a_name_that_is_no_count(refused: tuple[str, tuple[str, ...]]) -> None:
    name, problems = refused
    assert any(p.startswith("i-1/scavenge") and f"out of {name}" in p for p in problems)


def test_the_sheets_say_what_scavenge_carries_out_of(made: Catalogue) -> None:
    """What the post keeps for itself is a heap too, and so is the far pair's tank (EN130). Nobody carries out of them."""
    assert {name: (heap.start, heap.makes) for name, heap in made.heaps.items()} == {
        "heap": (264, "stones"), "near_roots": (400, None), "post_fuel": (672, None), "post_meals": (105, None), "far_oil": (0, None)}


def test_a_card_retired_by_the_count_it_carries_out_of_passes_its_share_on() -> None:
    old, new = line("haul", {"thing": 1}), line("fetch", {"thing": 1})
    assert old.standing
    retired = parse("mound<12")
    work = replace(old.standing, out_of=StoreId("mound"), retired_by=retired, share_to=(Case(ALWAYS, new.id),))
    made = replace(small(cards=(replace(old, standing=work), new), stores=("thing",)), heaps={StoreId("mound"): Heap(100, StoreId("thing"))})
    got: list[tuple[bool, object]] = []
    for count in (12, 11):
        town = begun(holding(mound=count), made, {**OPEN, (Fact.STATE, "mound"): count}).now().town
        got.append((mixes.retired(town, old.id), mixes.share_to(town, old.id)))
    assert got == [(False, new.id), (True, new.id)]
