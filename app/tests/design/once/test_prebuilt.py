"""A catalogue written for the tests is not read once a sheet or the compiling code has changed: a stale one would pass
every test while saying nothing of the change."""
import pickle
from pathlib import Path

from tests.design.once import prebuilt


def test_other_sheets_or_other_code_is_another_key(tmp_path: Path) -> None:
    code = [tmp_path / part for part in ("ashfall_app/design/build.py", "tools/compile_sheets.py", "tests/design/once/prebuilt.py")]
    for path in code:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("a", encoding="utf-8")
    sheets = {"i-1/play.jsonl": "a"}
    first = prebuilt.key(sheets, tmp_path)
    assert prebuilt.key(sheets, tmp_path) == first
    assert prebuilt.key({"i-1/play.jsonl": "b"}, tmp_path) != first
    assert prebuilt.key(sheets | {"i-1/lines.jsonl": ""}, tmp_path) != first
    for path in code:
        path.write_text("b", encoding="utf-8")
        assert prebuilt.key(sheets, tmp_path) != first, path.name
        path.write_text("a", encoding="utf-8")


def test_a_file_under_another_key_is_not_read(tmp_path: Path) -> None:
    held = tmp_path / "held.pickle"
    sheets = {"i-1/play.jsonl": "a"}
    held.write_bytes(f"{prebuilt.key(sheets)}\n".encode() + pickle.dumps("held"))
    assert prebuilt.read(sheets, held) == "held"
    assert prebuilt.read({"i-1/play.jsonl": "b"}, held) is None
