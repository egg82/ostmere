"""The compiled file gives back the catalogue it was written from, and refuses any other file."""
import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass, make_dataclass, replace
from fractions import Fraction
from pathlib import Path
from typing import Any

import pytest
from tools import compile_sheets as command

from ashfall_app.catalogue_file import load_catalogue
from ashfall_app.design import codec
from ashfall_app.design.cards import BillLine, Due
from ashfall_app.design.catalogue import Catalogue, CatalogueError
from ashfall_app.design.compile.build import digest
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.ids import BillId
from ashfall_app.design.records import Screen
from ashfall_app.engine.core.ids import LineKey


SMALL = Catalogue("sheets", (), {}, {}, {}, {}, (), {}, {}, (), {}, frozenset(), frozenset(), {}, (), frozenset())


@pytest.fixture(scope="module")
def written(tmp_path_factory: pytest.TempPathFactory, made: Catalogue) -> Path:
    """The real sheets, by the command the image build runs."""
    def compiled(files: Mapping[str, str], released: str) -> Catalogue:
        assert digest(files) == made.digest
        return made
    out = tmp_path_factory.mktemp("codec") / "build" / "catalogue.jsonl"
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(command, "compile_sheets", compiled)
        assert command.main([str(command.SHEETS), str(out)]) == 0
    return out


@pytest.fixture(scope="module")
def back(written: Path) -> Catalogue:
    return load_catalogue(written)


def test_the_loader_gives_back_what_the_sheets_compile_to(back: Catalogue, made: Catalogue) -> None:
    assert back == made


def test_what_was_loaded_writes_the_same_file(back: Catalogue, written: Path) -> None:
    """Equality can't tell True from 1, or one order of a mapping from another. The text can."""
    assert codec.dump(back) == written.read_text(encoding="utf-8")


def test_the_command_fails_and_writes_nothing_for_sheets_with_a_fault(
        tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    given = list[str]()

    def faulty(_: object, released: str) -> Catalogue:
        given.append(released)
        raise CatalogueError(("the first fault", "the second fault"))
    out, sheets = tmp_path / "catalogue.jsonl", tmp_path / "sheets"
    sheets.mkdir()
    assert command.main([str(sheets), str(out)]) == 1
    assert "no sheets" in capsys.readouterr().err
    (sheets / "words.jsonl").write_text("{}", encoding="utf-8")
    (tmp_path / "released.jsonl").write_text('{"id": "card/x"}', encoding="utf-8")
    monkeypatch.setattr(command, "compile_sheets", faulty)
    assert command.main([str(sheets), str(out)]) == 1
    assert given == ['{"id": "card/x"}']
    assert "the first fault\nthe second fault\n2 faults" in capsys.readouterr().err
    assert not out.exists()


def test_a_set_is_written_in_one_order_whatever_the_process() -> None:
    ids = [LineKey(name) for name in ("c", "a", "b")]
    assert '["{}","a","b","c"]' in codec.dump(replace(SMALL, line_ids=frozenset(ids))).split("\n")
    line = BillLine(BillId("x"), (), ALWAYS, None, frozenset(), frozenset(Due), 1, {}, {}, (), (), (), None)
    rows = codec.dump(replace(SMALL, bill=(line,))).split("\n")
    assert [row for row in rows if row.startswith('["Due"')] == ['["Due","DAY_10"]', '["Due","TURN"]', '["Due","WEEKLY"]']


def test_values_that_are_equal_and_not_the_same_stay_apart() -> None:
    odd = {"a": True, "b": 1, "c": 1.0, "d": Fraction(1), "e": (True,), "f": (1,), "g": [1], "h": "a\u2028b\x85c\nd", "i": None}
    made = replace(SMALL, screens=(Screen("scene", "x", ALWAYS, odd),))
    fields = codec.load(codec.dump(made)).screens[0].fields
    assert [(k, type(v), v) for k, v in fields.items()] == [(k, type(v), v) for k, v in odd.items()]
    assert repr(fields) == repr(odd)


def test_a_type_the_catalogue_cannot_hold_is_not_written() -> None:
    @dataclass(frozen=True)
    class Stranger:
        x: int
    for value in (Stranger(1), {1, 2}, b"x"):
        with pytest.raises(TypeError):
            codec.dump(replace(SMALL, screens=(Screen("scene", "x", ALWAYS, {"a": value}),)))


def _last(row: str) -> Callable[[list[str]], list[str]]:
    return lambda lines: [*lines[:-2], row, ""]


def _older(lines: list[str]) -> list[str]:
    return [json.dumps(json.loads(lines[0]) | {"version": "0" * 64}), *lines[1:]]


def _short(lines: list[str]) -> list[str]:
    return lines[:-2]


def _only(row: str) -> Callable[[list[str]], list[str]]:
    return lambda lines: [row]


@pytest.mark.parametrize(("spoil", "says"), [
    (_older, "compiled under other types"),
    (_only("{}"), "not a compiled catalogue"),
    (_only(""), "not a compiled catalogue"),
    (_short, "cut short"),
    (_last('["Nothing"]'), "can't be read"),
    (_last('["Catalogue","x"]'), "Catalogue has"),
    (_last('["()"]'), "isn't a catalogue"),
])
def test_any_other_file_is_refused(spoil: Callable[[list[str]], list[str]], says: str) -> None:
    with pytest.raises(CatalogueError, match=says):
        codec.load("\n".join(spoil(codec.dump(SMALL).split("\n"))))


def test_the_version_follows_every_type() -> None:
    def version(*fields: tuple[str, Any]) -> str:
        return codec.digest(codec.shapes(make_dataclass("Root", fields)))
    inner, more = make_dataclass("Inner", [("a", int)]), make_dataclass("Inner", [("a", int), ("b", int)])
    kinds = [version(("x", int)), version(("y", int)), version(("x", str)), version(("x", int), ("y", int)),
             version(("x", inner)), version(("x", more)), version(("x", tuple[inner, ...])), version(("x", inner | None))]
    assert len(set(kinds)) == len(kinds)
    assert version(("x", inner)) == kinds[4]
