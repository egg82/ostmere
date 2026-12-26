"""Credits (SC79): every name in the `by` of a sound or a piece of music, each once, A to Z, with its licence if it has one, and nothing of the sound."""
import json
from dataclasses import replace
from pathlib import Path

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.records import Screen
from ashfall_app.game.api import credits
from tests.story import small
from tests.story.conftest import made

__all__ = ["made"]
SHEETS = Path(__file__).resolve().parents[5] / "content/reset/sheets"


def piece(ident: str, kind: str, *by: tuple[str, str | None]) -> Screen:
    fields: dict[str, object] = {"kind": kind, "file": f"{ident}.wav", "credit": "one text"}
    if by:
        fields["by"] = tuple({"name": name, **({"licence": licence} if licence else {})} for name, licence in by)
    return Screen("pieces", ident, ALWAYS, fields)


def test_every_piece_of_the_sheets_that_says_by_is_listed(made: Catalogue):
    rows = [json.loads(line) for sheet in SHEETS.rglob("pieces*.jsonl") for line in sheet.read_text().splitlines() if line]
    said = {(who["name"], who.get("licence")) for row in rows for who in row.get("by", ())}
    assert said
    assert set(credits(made)) == said


def test_each_name_once_a_to_z_with_its_licence():
    small_made = replace(small.catalogue(), screens=(
        piece("one", "sound", ("zed", "CC BY 4.0")),
        piece("two", "sound", ("Ann", "CC BY 3.0"), ("Cy", "RemArc")),
        piece("three", "sound", ("zed", "CC BY 4.0")),
        piece("four", "sound", ("bo", "CC BY 4.0")),
        piece("five", "sound", ("Dee", None)),
        piece("drawing", "person", ("Painter", "CC BY 4.0")),
        piece("unsaid", "sound"),
    ))
    assert credits(small_made) == (("Ann", "CC BY 3.0"), ("bo", "CC BY 4.0"), ("Cy", "RemArc"), ("Dee", None), ("zed", "CC BY 4.0"))
