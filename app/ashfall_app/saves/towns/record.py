"""A line of the record as it is stored: its text, who said it and what brought it, as they were. Released names stay."""
import json
from typing import Any

from ...design.ids import PersonId
from ...engine.core.ids import LineKey
from ...game.told import Cause, DaySpoken, LinkTo, Voice


def write(said: DaySpoken) -> str:
    row: dict[str, Any] = {"line": str(said.line), "text": said.text, "voice": said.voice.value}
    if said.person is not None:
        row |= {"person": str(said.person), "name": said.name, "face": said.face}
    if said.struck:
        row["struck"] = True
    if said.cause is not None:
        row["by"] = {"to": said.cause.to.value, "id": said.cause.id, "words": said.cause.words}
    return json.dumps(row, ensure_ascii=False, separators=(",", ":"))


def read(line: str) -> DaySpoken:
    """A line from before causes were kept has none."""
    row: dict[str, Any] = json.loads(line)
    person, by = row.get("person"), row.get("by")
    return DaySpoken(LineKey(row["line"]), row["text"], Voice(row["voice"]), None if person is None else PersonId(person),
                     row.get("name"), row.get("face"), row.get("struck", False), None, (),
                     None if by is None else Cause(LinkTo(by["to"]), by["id"], by["words"]))
