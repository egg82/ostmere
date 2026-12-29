"""The opening as `main` plays it, recorded: `plays.jsonl`, read whole. Nothing of the old game is read for it.

One player takes each step a second after it can, never leaving. `base` is that play; the others differ from it by the
choice their `play` row names, and hold their rows only from the first that differs. Then, in order, a row for each thing
that happened, and one `end` row, the save at the instant the hand-over is reached.

- `at`: whole seconds since the save began. Rows of one instant run: a finished card, a trigger, what opens, a level, a
  chip, a beat, a line. An `act` is what the player did, and stands before what came of it.
- `done`: the first finish of a card, and every finish of one that has a cap.
- `wants`, on the first row of a card or a trigger: what it waited for and what it cost.
- `stores` in the `end` row: what is held and the cap, a part as a fraction."""
import json
from functools import cache
from pathlib import Path
from typing import Any

FILE = Path(__file__).with_name("plays.jsonl")
Row = dict[str, Any]


@cache
def records() -> tuple[Row, ...]:
    return tuple(json.loads(line) for line in FILE.read_text().splitlines())


@cache
def heads() -> dict[str, Row]:
    return {r["play"]: r for r in records() if r["kind"] == "play"}


@cache
def own(play: str) -> tuple[Row, ...]:
    """The rows written under a play, without the ones it shares with `base`."""
    return tuple(r for r in records() if r["play"] == play and r["kind"] not in ("play", "end"))


@cache
def rows(play: str) -> tuple[Row, ...]:
    shared = heads()[play]["starts_as_base_for"]
    return (*own("base")[:shared], *own(play))


@cache
def end(play: str) -> Row:
    (last,) = (r for r in records() if r["play"] == play and r["kind"] == "end")
    return last
