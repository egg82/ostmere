"""EN77, "Changing a released stretch": what would come months late to somebody long past a released stretch says so."""
import json
from dataclasses import replace

import pytest
from tests.design.design_sheets import compiled, files

from ashfall_app.design.catalogue import Catalogue, CatalogueError
from ashfall_app.design.compile import released
from ashfall_app.design.compile.build import compile_sheets
from ashfall_app.design.compile.source import Json
from ashfall_app.design.ids import StretchId
from ashfall_app.design.records import Line, Slot

pytestmark = pytest.mark.usefixtures("made")

FIRST = StretchId("i-0")


EVERY = StretchId("after-the-ending")


def _held(made: Catalogue, last: StretchId = EVERY) -> dict[str, released.Row]:
    return released.read_released(released.added("", made, last))


def _without(held: dict[str, released.Row], *names: str) -> dict[str, released.Row]:
    assert not set(names) - set(held)
    return {name: row for name, row in held.items() if name not in names}


def _line(made: Catalogue, slot: Slot) -> Line:
    """The first stretch's where it has one in that slot."""
    return next((line for line in made.lines[slot] if line.stretch == FIRST), made.lines[slot][0])


def _unheard(held: dict[str, released.Row], line: Line) -> dict[str, released.Row]:
    """As if no release had had any version of the line."""
    return {name: {k: v for k, v in row.items() if (k, v) != ("at", released.place(line))} for name, row in held.items()}


def _newcomers(made: Catalogue) -> list[str]:
    beat = next(b.id for b in made.beats.values() if b.stretch == FIRST)
    question = next(q.id for q in made.questions.values() if q.stretch == FIRST)
    card = next(c.id for c in made.cards.values() if c.stretch == FIRST)
    slots = (Slot.CHATTER, Slot.JOURNAL, Slot.NAG, Slot.SCREEN)
    return [f"beat/{beat}", f"question/{question}", f"card/{card}", *(f"line/{_line(made, slot).id}" for slot in slots)]


@pytest.mark.parametrize("which", range(7), ids=["beat", "question", "card", "chatter", "journal", "nag", "screen"])
def test_what_is_added_to_a_released_stretch_is_refused_unless_it_says_it_may_join(which: int) -> None:
    made = compiled()
    name = _newcomers(made)[which]
    held = _without(_held(made), name)
    if name.startswith("line/"):
        line = next(line for group in made.lines.values() for line in group if f"line/{line.id}" == name)
        held = _unheard(held, line)
    found = list(released.newcomers(made, held, frozenset()))
    stretch = released.ids(made)[name]
    assert [p.partition(":")[0] for p in found] == [name]
    assert '"late": true' in found[0] and f"!(...)` with {stretch}'s `ends`" in found[0]
    assert not list(released.newcomers(made, held, frozenset({name})))


def test_new_versions_the_lines_of_now_and_a_stretch_not_yet_released_are_free() -> None:
    made = compiled()
    held = _held(made, StretchId("i-1"))
    line = next(line for line in made.lines[Slot.CHATTER] if line.stretch == "i-1")
    version = replace(line, id=type(line.id)("a_new_version"))
    now = tuple(replace(line, id=type(line.id)(f"new_{slot.value}"), where=slot) for slot in (Slot.GOAL, Slot.RETURN, Slot.RAID))
    later = replace(line, id=type(line.id)("of_later"), stretch=StretchId("i-2"), seq=line.seq + 1000)
    lines = {**made.lines, Slot.CHATTER: (*made.lines[Slot.CHATTER], version, later), Slot.GOAL: (*made.lines[Slot.GOAL], *now)}
    assert not list(released.newcomers(replace(made, lines=lines), held, frozenset()))
    moved = replace(version, id=type(line.id)("another_seq"), seq=line.seq + 1000)
    lines = {**made.lines, Slot.CHATTER: (*made.lines[Slot.CHATTER], moved)}
    assert [p.partition(":")[0] for p in released.newcomers(replace(made, lines=lines), held, frozenset())] == ["line/another_seq"]


@pytest.mark.parametrize(("record", "may"), [
    ({"late": True}, True),
    ({"late": False}, False),
    ({}, False),
    ({"when": "!(over & done)"}, True),
    ({"when": "seen:x & !( over&done )"}, True),
    ({"when": "(seen:x | seen:y) & !(over & done)"}, True),
    ({"when": "!(over & done) & seen:x"}, False),
    ({"when": "seen:x | !(over & done)"}, False),
    ({"when": "seen:x & !(over)"}, False),
    ({"when": "seen:x & (over & done)"}, False),
])
def test_the_guard_is_compared_as_it_is_parsed(record: Json, may: bool) -> None:
    stretch = replace(compiled().stretches[0], ends=released.parse("over & done"))
    rows = {"beats": [(stretch.id, {"id": "b", **record})]}
    assert released.may_join(rows, (stretch,)) == ({"beat/b"} if may else set())


@pytest.fixture(scope="module")
def refused() -> tuple[tuple[str, ...], list[str]]:
    """The real sheets against a released file that lacks three records: one says `late`, one has the guard, one neither."""
    found = dict(files())
    made = compiled()
    ends = json.loads(found["i-1/stretch.json"])["ends"]
    spoken = next(line for line in made.lines[Slot.CHATTER] if line.stretch == "i-1")
    beat, card, line = _newcomers(made)[0], _newcomers(made)[2], f"line/{spoken.id}"
    for path, name, more in (("i-0/beats.jsonl", beat, "late"), ("i-1/lines.jsonl", line, "guard")):
        rows = [json.loads(row) for row in found[path].splitlines() if row.strip()]
        row = next(r for r in rows if r["id"] == name.partition("/")[2])
        row |= {"late": True} if more == "late" else {"when": f"({row['when']}) & !({ends})"}
        found[path] = "\n".join(map(json.dumps, rows))
    held = _without(_held(made), beat, line, card)
    held = _unheard(held, spoken)
    try:
        compile_sheets(found, "\n".join(map(json.dumps, held.values())))
    except CatalogueError as fault:
        return fault.problems, [card]
    return (), [card]


def test_the_compile_refuses_only_the_one_that_says_neither(refused: tuple[tuple[str, ...], list[str]]) -> None:
    problems, names = refused
    assert [p.partition(":")[0] for p in problems] == names
