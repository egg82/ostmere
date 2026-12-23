"""The page's own words of the opening that are today's: main's exact text, by the key that `from` names (#1063)."""
import json
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]


def test_each_word_is_mains_exact_text() -> None:
    rows = [json.loads(line) for line in (ROOT / "content/reset/sheets/i-0/ui-words.jsonl").read_text().splitlines()]
    words = {row["id"]: row for row in rows if row["kind"] == "state"}
    assert words.keys() >= {"coming_new", "coming_later", "first_mix", "mix_after"}
    for row in words.values():
        path, key = row["from"].removeprefix("today:").split("#")
        assert row["text"] == tomllib.loads((ROOT / path).read_text())["text"][key], row["id"]
