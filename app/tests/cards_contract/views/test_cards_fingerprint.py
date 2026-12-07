"""The engine's outputs over the rich world, recorded: each rich save's text, lines, view and forecast after half a game
day, and after its modifier stack changes while its chips and unlock set stay the same objects (what the engine's
caches across saves key on, memo.PartsMemo). A change that makes the engine faster must leave these alone; one that
changes what the engine does re-records them on purpose, with RECORD=1 printing the new values."""
import hashlib
import os
from dataclasses import replace
from functools import cache

import pytest

from ashfall_app.engine import (
    HANDS, FlowKind, LaneSpeed, RateRef, Rules, Save, StoreId, UnlockKind, advance_logged, encode, forecast, view,
)
from cards_world import G, X, add, mul, rich_rules, rich_saves

DAY_S = 86_400
PROBES = (mul(LaneSpeed(HANDS), 7000, "probe"), add(RateRef(G, FlowKind.MAKE, X), -2500, "probe"))
RUNS = 3   # a half day on the save, then an eighth under each probe
RECORDED = {   # per save, the fingerprint of each run
    0: ('ae30f7799b83e894', '7cebe53055497bb9', '475d939b34895794'),
    1: ('1e95fa804e2f7f4f', '2cca982bb2ca7c6f', '4fcec330c127a6db'),
    2: ('6e53862825d66d77', '53b10f8b4fbc311d', 'd8c4b8b835f78754'),
    3: ('9e58cd55a1a2466d', '3ed2fa72d93c575b', '426151160a5a2428'),
    4: ('e3e01e3679c3c4e2', '3b6aef376c7218eb', '2045b1ad101bd79e'),
    5: ('983e218b5837bd5d', 'c6bac4a48529ea1f', 'ab2523622b9f7af2'),
    6: ('26a0ea8b0ab71a92', '72e09de238b9692e', '203bf61b6bae01fc'),
    7: ('bfd4880d205d7d37', 'be7f4d33160bf315', '1459e60d659ccabb'),
    8: ('1336063d33890fd5', '3c4e373e21871343', '977873617e9e9ade'),
    9: ('0ec0582381819e90', '2fee104ffaa77a9e', '6e1483ef85facec5'),
    10: ('72d42fcb26ce4716', '09fba5763bbaf7ac', '8a18474113a40ae5'),
}


def _shown(save: Save) -> tuple[StoreId, ...]:
    return tuple(StoreId(u.id) for u in save.unlocked if u.kind is UnlockKind.STORE)


def _outputs(save: Save, r: Rules, seconds: int) -> str:
    step = advance_logged(save, r, save.time + seconds)
    ahead = forecast(save, r, save.time + 6 * 3600, _shown(save))
    return repr((encode(step.save, r), step.lines, view(step.save, r), ahead))


@cache
def _world() -> tuple[Rules, list[Save]]:
    return rich_rules(), rich_saves()


def fingerprint(i: int, run: int) -> str:
    r, saves = _world()
    s = saves[i]
    if run == 0:
        return hashlib.sha256(_outputs(s, r, DAY_S // 2).encode()).hexdigest()[:16]
    return hashlib.sha256(_outputs(replace(s, modifiers=s.modifiers + (PROBES[run - 1],)), r, DAY_S // 8).encode()).hexdigest()[:16]


@pytest.mark.parametrize("run", range(RUNS))
@pytest.mark.parametrize("i", sorted(RECORDED))
def test_the_engine_gives_the_recorded_outputs(i: int, run: int):
    got = fingerprint(i, run)
    if os.environ.get("RECORD"):
        print(f"{i}: {got!r},")
    assert got == RECORDED[i][run]
