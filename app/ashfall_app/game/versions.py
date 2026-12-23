"""The save's versions. A change to any type the save holds raises SAVE_FORMAT by one step, once the game is released."""
from collections.abc import Callable, Mapping
from dataclasses import dataclass

from .codec import Json

RELEASED = False
"""Set at the first release and never unset. Until then the shape may change with no step, and no save made before is kept."""


@dataclass(frozen=True)
class Step:
    """From one format to the next. A field that is new, moved or changed is named in `touches`; everything else must come through
    as it was, and tests/game/test_kept_saves.py checks that on the file kept from each format."""

    change: Callable[[dict[str, Json]], dict[str, Json]]
    """Takes the whole document and gives the next one, `format` aside. It reads no catalogue and uses no type of today's code,
    because those move on and a step doesn't."""
    touches: tuple[str, ...]
    """Places, as `economy.cards.*.stage`. What is under one is covered by it."""


STEPS: Mapping[int, Step] = {}
"""By the format each one starts from."""

SAVE_FORMAT = 1 + len(STEPS)


def upgraded(doc: dict[str, Json], steps: Mapping[int, Step], newest: int) -> dict[str, Json]:
    """The document in the newest format. Its `format` must be a whole number from 1 to `newest`."""
    at = doc["format"]
    assert isinstance(at, int)
    while at < newest:
        doc = steps[at].change(doc) | {"format": at + 1}
        at += 1
    return doc
