"""EN77: what a release had by name is in content/reset/released.jsonl, and the compile refuses to lose it or to use it again."""
import json
from collections.abc import Callable
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

import pytest
from tests.design.design_sheets import SHEETS, compiled, files

from ashfall_app.design.catalogue import Catalogue, CatalogueError
from ashfall_app.design.compile import released
from ashfall_app.design.compile.build import compile_sheets
from ashfall_app.design.conditions import ALWAYS, Case, Join, Not
from ashfall_app.design.ids import BeatId, StretchId
from ashfall_app.design.records import Slot
from ashfall_app.engine.core.ids import CardId, OfferId, StoreId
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


@pytest.fixture(scope="module")
def whole(made: Catalogue) -> dict[str, released.Row]:
    return released.read_released(released.added("", made, EVERY))


@pytest.mark.parametrize("lose", [_without_card, _without_value, _without_skill, _without_place, _without_outcome, _moved_line],
                         ids=lambda f: f.__name__)
def test_what_a_release_had_may_not_go(lose: Callable[[Catalogue], tuple[Catalogue, str]], whole: dict[str, released.Row]) -> None:
    assert not list(released.kept(compiled(), whole))
    made, name = lose(compiled())
    assert f"{name}: a release had it, and it isn't here" in list(released.kept(made, whole))


def test_no_row_takes_an_id_out() -> None:
    held = released.read_released(json.dumps({"id": "card/taken_out", "gone": True}))
    assert list(released.kept(compiled(), held)) == ["card/taken_out: a release had it, and it isn't here"]


@pytest.fixture(scope="module")
def unwanted() -> tuple[Catalogue, dict[str, str]]:
    """The real sheets with one record of each kind set to `"when": "!always"`, and the id of each."""
    found = dict(files())
    taken = dict[str, str]()
    for kind, path, slot in (("beats", "i-1/beats.jsonl", ""), ("offers", "i-1/offers.jsonl", ""),
                             ("play", "i-1/play.jsonl", ""), ("lines", "i-1/lines.jsonl", "chatter")):
        rows = [json.loads(line) for line in found[path].splitlines() if line.strip()]
        row = next(r for r in rows if not slot or r["in"] == slot)
        row["when"], taken[kind] = "!always", row["id"]
        found[path] = "\n".join(map(json.dumps, rows))
    return compile_sheets(found), taken


def test_what_is_not_wanted_any_more_compiles_and_never_holds(unwanted: tuple[Catalogue, dict[str, str]]) -> None:
    made, taken = unwanted
    whens = (made.beats[BeatId(taken["beats"])].when, made.questions[OfferId(taken["offers"])].when,
             made.cards[CardId(taken["play"])].when, next(line.when for line in made.lines[Slot.CHATTER] if line.id == taken["lines"]))
    for when in whens:
        assert isinstance(when, Join) and when.every and Not(ALWAYS) in when.parts


def test_an_id_of_a_later_stretch_may_go() -> None:
    made = compiled()
    first = _ids(released.added("", made, StretchId("i-0")))
    order = {s.id: s.order for s in made.stretches}
    late = next(i for i, c in made.cards.items() if order[c.stretch] == 1)
    assert f"card/{late}" not in first and f"card/{late}" in _ids(released.added("", made, LAST))
    assert {"stretch/i-0", "skill/smithing", "state/game:mark"} <= first and "stretch/i-1" not in first
    held = released.read_released("\n".join(json.dumps({"id": i}) for i in first))
    less = replace(made, cards={i: c for i, c in made.cards.items() if i != late})
    assert not [p for p in released.kept(less, held) if p.startswith(f"card/{late}:")]


def test_an_id_of_no_stretch_is_in_once_a_released_stretch_names_it() -> None:
    made = compiled()
    early, late = (next(c for c in made.cards.values() if c.stretch == at) for at in ("i-0", "i-1"))
    cards = {c.id: replace(c, inputs=(Case(ALWAYS, {StoreId(store): Fraction(1)}),))
             for c, store in ((early, "planted_early"), (late, "planted_late"))}
    stores = made.stores | {StoreId("planted_early"), StoreId("planted_late")}
    held = _ids(released.added("", replace(made, cards={**made.cards, **cards}, stores=stores), StretchId("i-0")))
    assert "store/planted_early" in held and "store/planted_late" not in held


def test_every_effect_is_of_a_stretch_that_is_there() -> None:
    made = compiled()
    stretches = {s.id for s in made.stretches} | {""}
    assert {at for name, at in released.ids(made).items() if name.startswith("effect/")} <= stretches


def test_adding_keeps_what_was_there() -> None:
    before = '{"id": "card/taken_out"}\n{"id": "card/lost_one"}\n'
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
        raise CatalogueError(("card/x: a release had it, and it isn't here",))

    args, file = _tool(tmp_path, monkeypatch, refuse)
    assert release_ids.main(args) == 1 and file.read_bytes() == b""


@pytest.mark.parametrize("args", [[], ["i-99"]])
def test_the_tool_asks_for_a_stretch_it_knows(args: list[str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    given, file = _tool(tmp_path, monkeypatch, _compiles)
    assert release_ids.main([*args, *given[1:]] if args else []) == 1 and file.read_bytes() == b""
