"""What is wrong with the crews: a person, a state or a crew that isn't there."""
from __future__ import annotations

from collections.abc import Iterator
from typing import TYPE_CHECKING

from sheet_model import Record, Sheet

if TYPE_CHECKING:
    from sheet_check import Names


def problems(sheet: Sheet, names: Names) -> Iterator[str]:
    for crew in sheet["crews"]:
        yield from (f"crew {crew['crew']}: {w}" for w in _crew(crew, names))
    for card in sheet["play"]:
        by: Record = card.get("crew") or Record()
        if by.get("kind") == "crew" and by["of"] not in names.crews:
            yield f"card {card['id']}: no crew called {by['of']}"
        if by.get("kind") == "state" and by["of"] not in names.by["state"]:
            yield f"card {card['id']}: no state called {by['of']!r} for its crew"


def _crew(crew: Record, names: Names) -> Iterator[str]:
    yield from names.wrong(crew["when"])
    listed: list[str | Record] = crew["members"]
    members: list[Record] = [m if isinstance(m, dict) else {"person": m} for m in listed]
    for member in members:
        yield from names.wrong(member.get("when", "always"))
    held: list[str] = crew["hold"]
    lead: list[str] = [crew["lead"]] if crew["lead"] else []
    yield from (f"nobody called {p}" for p in [*(m["person"] for m in members), *held, *lead] if p not in names.people)
    if isinstance(crew["size"], str) and crew["size"] not in names.by["state"]:
        yield f"no state called {crew['size']!r} for its size"
