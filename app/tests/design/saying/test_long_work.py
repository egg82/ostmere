"""The town's long work is written in the lines files, under `long_work:<row>` (format.md, Lines)."""
from typing import Any

from ashfall_app.design.compile.source import Source, read
from ashfall_app.design.compile.story import Lines, by_place
from ashfall_app.design.conditions import Atom, Fact
from ashfall_app.design.effect_sheets import known
from ashfall_app.design.targets import Targets

FILES = {f"i-{n}/stretch.json": f'{{"id": "i-{n}", "opens": "always", "ends": "never"}}' for n in (1, 2)}
ROW: dict[str, Any] = {"in": "long_work:road", "seq": 1, "who": "telling", "when": "always", "text": "A row."}


def test_a_row_is_looked_at_from_the_latest_stretch_back_as_written_and_waits_for_its_stretch() -> None:
    src = Source({**read(FILES), "states": []}, Targets(iter(()), known({})))
    compiler = Lines(src, {}, {})
    made = [compiler.line(at, {**ROW, "id": name}) for at, name in (("i-1", "old"), ("i-1", "old.v2"), ("i-2", "new"), ("i-2", "new.v2"))]
    assert [x.id for x in by_place(src, made)["long_work:road"]] == ["new", "new.v2", "old", "old.v2"]
    assert all(Atom(Fact.OPENED, x.stretch) in (x.when, *getattr(x.when, "parts", ())) for x in made)
