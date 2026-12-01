"""content/beats.yaml in the form play reads it (keys.py): what its readers in play code return, never its raw text, so a
gate, a side-layer entry or a comment, which no play reads, re-keys nothing. The readers are tests/dayone/player/beats.py
(day one's promises, each id's target_day) and tests/daytwo/readouts/abs_band.py (the pace). A target day goes in the key
of the chapter whose block of beats.yaml holds the entry it is read from (tests/weektwo/chapters.toml `beats`), every
other one in what every chapter reads, so a new chapter's block re-keys only that chapter."""
import json
import re

from tests.dayone.player.beats import day_one_promises, near_promise_beats, target_days
from tests.daytwo.readouts.abs_band import pace_of

BLOCK = re.compile(r"^(\w+):", re.M)


def block_starts(text: str) -> list[tuple[int, str]]:
    """Each top-level key of the file with where it starts, in file order."""
    return [(m.start(), m.group(1)) for m in BLOCK.finditer(text)]


def block_at(starts: list[tuple[int, str]], pos: int) -> str:
    return next((name for at, name in reversed(starts) if at <= pos), "")


def own_days(text: str) -> dict[str, dict[str, int]]:
    """Each id's target day, by the top-level block its entry is read from."""
    starts = block_starts(text)
    found: dict[str, dict[str, int]] = {}
    for beat, (day, pos) in target_days(text).items():
        found.setdefault(block_at(starts, pos), {})[beat] = day
    return found


def shared_form(text: str, owned: set[str]) -> str:
    """What every chapter's play reads of the file: the pace, day one's promises, and every target day not in a block
    a chapter owns (`owned`)."""
    pace = pace_of(text)
    days = {block: found for block, found in own_days(text).items() if block not in owned}
    promises = {b: [sorted(o), sorted(p)] for b, (o, p) in sorted(day_one_promises(text).items())}
    return json.dumps({"scale": pace.scale, "targets": dict(pace.targets), "near": sorted(near_promise_beats(text)),
                       "promises": promises, "days": days}, sort_keys=True)


def chapter_form(text: str, blocks: list[str]) -> str:
    """The target days a chapter's own blocks give."""
    days = own_days(text)
    return json.dumps({block: days.get(block, {}) for block in blocks}, sort_keys=True)
