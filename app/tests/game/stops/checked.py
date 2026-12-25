"""Every reuse of a settled town, checked: the town is settled anew too, and both must be the same, field by field."""
from collections import Counter
from dataclasses import fields
from typing import Any

import pytest

from ashfall_app.economy.loop import Instant, Loop, events
from ashfall_app.economy.settling.alike import Settled
from ashfall_app.economy.state import Economy

ANSWERS = tuple(f.name for f in fields(Instant) if f.name not in ("town", "day"))


def check_every_reuse(monkeypatch: pytest.MonkeyPatch) -> Counter[str]:
    """How many were checked: each reused `town`, and those in which nothing was due (`still`)."""
    checked, settled, due_in = Counter[str](), vars(Loop)["_settled"], vars(Loop)["_due"]

    def twice(loop: Loop) -> Instant:
        own, raw, stands, stood = vars(loop), loop.economy, loop.live.stands, loop.stood
        last = own["_last"]
        at: Instant = settled(loop)
        known = loop.settled.hit
        if last and last[0] is stands and last[1].town.economy is raw or known is None or known.raw is raw:
            return at
        keep, mine, counts = dict(own), loop.economy, dict(loop.live.counts)
        own |= {"settled": Settled(), "_last": None, "economy": raw, "_turns": []}
        true: Instant = settled(loop)
        wrong = [*_apart("counts", counts, dict(loop.live.counts)), *_economies(mine, loop.economy), *_instants(at, true)]
        assert not wrong and loop.live.stands is stands and loop.stood == stood, f"reused at {raw.time}, settled at {known.raw.time}: {wrong}"
        checked["town"] += 1
        if known.still:
            loop.economy = mine
            due = due_in(loop, true, frozenset())
            assert due is not None and loop.economy == mine, f"still at {raw.time}: {_economies(mine, loop.economy)} {loop.afresh} {loop.sets}"
            checked["still"] += 1
        own |= keep
        return at
    monkeypatch.setattr(Loop, "_settled", twice)
    return checked


def _economies(mine: Economy, true: Economy) -> list[str]:
    return [x for f in fields(Economy) for x in _apart(f.name, getattr(mine, f.name), getattr(true, f.name))]


def _instants(mine: Instant, true: Instant) -> list[str]:
    stops = _apart("events", sorted(set(events(mine))), sorted(set(events(true))))
    table = [x for f in fields(mine.table) for x in _apart(f"table.{f.name}", getattr(mine.table, f.name), getattr(true.table, f.name))]
    return [*(x for name in ANSWERS if name != "table" for x in _apart(name, getattr(mine, name), getattr(true, name))), *table, *stops]


def _apart(name: str, mine: Any, true: Any) -> list[str]:
    """The field, and each store or whatever else it is by that isn't the same."""
    if mine == true:
        return []
    if hasattr(mine, "items"):
        return [f"{name}[{k}]: {mine.get(k)} for {true.get(k)}" for k in sorted({*mine, *true}, key=str) if mine.get(k) != true.get(k)]
    if hasattr(mine, "symmetric_difference"):
        return [f"{name}: {sorted(map(str, mine ^ true))}"]
    return [f"{name}: {mine} for {true}"]
