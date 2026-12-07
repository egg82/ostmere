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
    0: ('4549cdc39de1dd97', '0d2729dd885647db', 'e455b05cc67a1c8f'),
    1: ('0f7ff5c9d86c715e', '7c8cf1cf849a4b74', '1b873db1040ab06c'),
    2: ('f0306ebd43145aee', 'd5256f0f1218f147', '0afadb42706bb87a'),
    3: ('757c676da3298997', '925ab0fac8b15dcd', '0a502bf711a8b4fa'),
    4: ('aa35fba49aae1773', '498003cb73572f54', '6e6e6c2ef24dba22'),
    5: ('fbe271bafe6e9933', '76e0582ee43dad78', '359bd0b66a8df509'),
    6: ('b692509851556f36', '0aa5288c52ba2bbc', 'be9d84a6b71d56a7'),
    7: ('00c3bf7421c6bff5', '74826331a5775e1b', '4b9ddd72493165b9'),
    8: ('ea503c6f2ce080b3', '3a147eb6e922cb59', '0216b816ab4f3e95'),
    9: ('9d981a112ffe7bd1', '4a80447c4457b011', '1d9c4dc9a5d73c99'),
    10: ('e0a3d2baedfa9ccb', '273ded0d63e3f014', '2f62a0f76c059f78'),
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
