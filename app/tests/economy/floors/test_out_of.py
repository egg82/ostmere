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


WRONG = {"scavenge": "no_such", "stream_bed": "season"}
"""Two lines of the sheets, each given a name that is no count."""


@pytest.fixture(scope="module")
def refused() -> tuple[str, ...]:
    """What one compile says of both."""
    path = "i-1/play.jsonl"
    rows: list[dict[str, Any]] = [json.loads(text) for text in files()[path].splitlines() if text.strip()]
    rows = [{**row, "out_of": WRONG[row["id"]]} if row["id"] in WRONG else row for row in rows]
    return compile_found(files() | {path: "\n".join(map(json.dumps, rows))})[1]


@pytest.mark.parametrize(("card", "name"), WRONG.items())
def test_the_compile_refuses_a_name_that_is_no_count(refused: tuple[str, ...], card: str, name: str) -> None:
    assert any(p.startswith(f"i-1/{card}") and f"out of {name}" in p for p in refused)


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
