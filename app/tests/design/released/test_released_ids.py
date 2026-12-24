"""EN77: what a release had by name is in content/reset/released.jsonl, and the compile refuses to lose it or to use it again."""
import json
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import pytest
from tests.design.design_sheets import SHEETS, compiled

from ashfall_app.design.catalogue import Catalogue, CatalogueError
from ashfall_app.design.compile import released
from ashfall_app.design.ids import StretchId
from tools import release_ids

pytestmark = pytest.mark.usefixtures("made")

LAST = StretchId("i-1")
EVERY = StretchId("after-the-ending")


def _ids(text: str) -> set[str]:
    return {json.loads(line)["id"] for line in text.splitlines()}


def _without_value(made: Catalogue) -> tuple[Catalogue, str]:
    season = next(s for s in made.states.values() if s.id == "season")
    gone = season.values[-1]
    return replace(made, states={**made.states, season.id: replace(season, values=season.values[:-1])}), f"value/season={gone}"


def _without_skill(made: Catalogue) -> tuple[Catalogue, str]:
    return replace(made, screens=tuple(s for s in made.screens if s.id != "skill:woodcutting")), "skill/woodcutting"


def _without_card(made: Catalogue) -> tuple[Catalogue, str]:
    return replace(made, cards={i: c for i, c in made.cards.items() if i != "hearth"}), "card/hearth"


def _without_place(made: Catalogue) -> tuple[Catalogue, str]:
    return replace(made, screens=tuple(s for s in made.screens if (s.kind, s.id) != ("pages", "camp"))), "place/camp"


def _without_outcome(made: Catalogue) -> tuple[Catalogue, str]:
    card = next(c for c in made.cards.values() if c.outcomes)
    cut = replace(card, outcomes=card.outcomes[1:])
    return replace(made, cards={**made.cards, card.id: cut}), f"outcome/{card.id}/{card.outcomes[0].id}"


def _moved_line(made: Catalogue) -> tuple[Catalogue, str]:
    where, group = next((w, g) for w, g in made.lines.items() if g[0].stretch == "i-0")
    line = group[0]
    return replace(made, lines={**made.lines, where: (replace(line, seq=line.seq + 1000), *group[1:])}), f"seq/{line.id}={line.seq}"


@pytest.mark.parametrize("lose", [_without_card, _without_value, _without_skill, _without_place, _without_outcome, _moved_line],
                         ids=lambda f: f.__name__)
def test_what_a_release_had_may_not_go(lose: Callable[[Catalogue], tuple[Catalogue, str]]) -> None:
    held = released.read_released(released.added("", compiled(), EVERY))
    assert not list(released.kept(compiled(), held))
    made, name = lose(compiled())
    assert f"{name}: a release had it, and it is neither here nor reserved" in list(released.kept(made, held))


@pytest.mark.parametrize("name", ["value/season=still", "skill/woodcutting"])
def test_a_reserved_one_is_not_used_again(name: str) -> None:
    held = released.read_released(json.dumps({"id": name, "gone": True}))
    assert list(released.kept(compiled(), held)) == [f"{name}: reserved, and used again"]


def test_an_id_of_a_later_stretch_may_go_and_one_of_no_stretch_is_always_in() -> None:
    made = compiled()
    first = _ids(released.added("", made, StretchId("i-0")))
    order = {s.id: s.order for s in made.stretches}
    late = next(i for i, c in made.cards.items() if order[c.stretch] == 1)
    assert f"card/{late}" not in first and f"card/{late}" in _ids(released.added("", made, LAST))
    assert {"stretch/i-0", "skill/smithing", "state/game:mark"} <= first and "stretch/i-1" not in first
    held = released.read_released("\n".join(json.dumps({"id": i}) for i in first))
    less = replace(made, cards={i: c for i, c in made.cards.items() if i != late})
    assert not [p for p in released.kept(less, held) if p.startswith(f"card/{late}:")]


def test_every_effect_is_of_a_stretch_that_is_there() -> None:
    made = compiled()
    stretches = {s.id for s in made.stretches} | {""}
    assert {at for name, at in released.ids(made).items() if name.startswith("effect/")} <= stretches


def test_adding_keeps_what_was_there() -> None:
    before = '{"id": "card/taken_out", "gone": true}\n{"id": "card/lost_one"}\n'
    after = released.added(before, compiled(), StretchId("i-0"))
    assert set(before.splitlines()) <= set(after.splitlines())


def _compiles(files: dict[str, str], text: str) -> Catalogue:
    return compiled()


def _tool(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, result: Callable[[dict[str, str], str], Catalogue]) -> tuple[list[str], Path]:
    """The tool on a sheets folder of one file, with the compile of the real sheets stood in: it alone takes seconds."""
    sheets = tmp_path / "sheets"
    sheets.mkdir()
    (sheets / "one.jsonl").write_text((SHEETS / "pages.jsonl").read_text(encoding="utf-8"), encoding="utf-8")
    (tmp_path / "released.jsonl").write_text("", encoding="utf-8")
    monkeypatch.setattr(release_ids, "compile_sheets", result)
    return ["i-0", str(sheets)], tmp_path / "released.jsonl"


def test_the_tool_run_twice_changes_nothing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    args, file = _tool(tmp_path, monkeypatch, _compiles)
    assert release_ids.main(args) == 0
    once = file.read_bytes()
    assert b'"stretch/i-0"' in once
    assert release_ids.main(args) == 0
    assert file.read_bytes() == once


def test_the_tool_writes_nothing_over_sheets_that_lost_one(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(files: dict[str, str], text: str) -> Catalogue:
        raise CatalogueError(("card/x: a release had it, and it is neither here nor reserved",))

    args, file = _tool(tmp_path, monkeypatch, refuse)
    assert release_ids.main(args) == 1 and file.read_bytes() == b""


@pytest.mark.parametrize("args", [[], ["i-99"]])
def test_the_tool_asks_for_a_stretch_it_knows(args: list[str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    given, file = _tool(tmp_path, monkeypatch, _compiles)
    assert release_ids.main([*args, *given[1:]] if args else []) == 1 and file.read_bytes() == b""
