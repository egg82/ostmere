"""Credits (SC79): every name in the `by` of a sound or a piece of music, each once, A to Z, with its licence if it has one, and nothing of the sound."""
import json
from pathlib import Path

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.game.api import credits
from tests.story.conftest import made

__all__ = ["made"]
SHEETS = Path(__file__).resolve().parents[5] / "content/reset/sheets"


def test_every_piece_of_the_sheets_that_says_by_is_listed(made: Catalogue):
    rows = [json.loads(line) for sheet in SHEETS.rglob("pieces*.jsonl") for line in sheet.read_text().splitlines() if line]
    said = {(who["name"], who.get("licence")) for row in rows for who in row.get("by", ())}
    assert said
    assert set(credits(made)) == said
