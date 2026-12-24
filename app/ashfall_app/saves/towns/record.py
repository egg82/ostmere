"""A line of the record as it is stored: its text and who said it, as they were. Released names stay."""
import json
from typing import Any

from ...design.ids import PersonId
from ...engine.core.ids import LineKey
from ...game.told import Spoken, Voice


def write(said: Spoken) -> str:
    row: dict[str, Any] = {"line": str(said.line), "text": said.text, "voice": said.voice.value}
    if said.person is not None:
        row |= {"person": str(said.person), "name": said.name, "face": said.face}
    if said.struck:
        row["struck"] = True
    return json.dumps(row, ensure_ascii=False, separators=(",", ":"))


def read(line: str) -> Spoken:
    row: dict[str, Any] = json.loads(line)
    person = row.get("person")
    return Spoken(LineKey(row["line"]), row["text"], Voice(row["voice"]), None if person is None else PersonId(person),
                  row.get("name"), row.get("face"), row.get("struck", False), None, ())
