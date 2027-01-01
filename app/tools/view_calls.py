"""The live game's speed gate (CI's `engine-bench` job): the game's own function calls in one view and one action of a
large town, against the counts held in tests/held/view_calls.json.

Run from app/ with the catalogue compiled:

    python -m tools.view_calls                  # exit 1: over a held count, or so far under that it is stale
    python -m tools.view_calls --town F.save    # the counts of another town, nothing held against them

A call count does not move with the runner's speed, the process's hash seed or the clock. Only code under ashfall_app is
counted, so the Python version's library and the packages don't move it. A first action and view go uncounted: the
counted ones run with the process's caches warm, as a server's are.

The town, tests/game/returns/large.save, is the driver's play (tools.drive), no person's: to the end of ii-2 under the
default policy, then on with `--from` and {"stuck_after": 60} until nothing was new. An older format is read through
game/versions.py, as the other kept towns are.

Exit 2 is a run that measured nothing.
"""
import argparse
import json
import sys
import time
from collections.abc import Callable
from pathlib import Path
from types import CodeType

import ashfall_app
from ashfall_app.catalogue_file import CATALOGUE, EDGE, load_catalogue
from ashfall_app.game import actions, api
from ashfall_app.game.save import decode, encode

APP = Path(__file__).resolve().parents[1]
TOWN = APP / "tests/game/returns/large.save"
HELD = APP / "tests/held/view_calls.json"
GAME = str(Path(ashfall_app.__file__).parent) + "/"
STALE_UNDER = 0.6  # of the held count (docs/engineering.md, "The engine's speed gate")


class NothingMeasured(Exception):
    pass


def counted(run: Callable[[], object]) -> int:
    """How many times `run` enters a function of the game's."""
    mon, tool, calls = sys.monitoring, sys.monitoring.PROFILER_ID, 0

    def entered(code: CodeType, _offset: int) -> object:
        nonlocal calls
        if not code.co_filename.startswith(GAME):
            return mon.DISABLE
        calls += 1
        return None

    mon.use_tool_id(tool, "view_calls")
    try:
        mon.register_callback(tool, mon.events.PY_START, entered)
        mon.restart_events()
        mon.set_events(tool, mon.events.PY_START)
        run()
    finally:
        mon.set_events(tool, 0)
        mon.free_tool_id(tool)
    return calls


def measure(town: Path) -> dict[str, int]:
    """The calls of the page's next action (the queue set as it is, five seconds on) and of the view of the town."""
    catalogue = load_catalogue(CATALOGUE, EDGE)
    save = decode(town.read_text())
    save = api.visit(save, catalogue, save.economy.time + 5, True).save
    while save.story.unshown:
        seen = api.act(save, catalogue, save.economy.time, actions.SceneShown(save.story.unshown[0].beat), save.actions)
        if not isinstance(seen, api.Done):
            raise NothingMeasured(f"a scene of {town.name} could not be marked shown")
        save = seen.save
    text = encode(save)  # each run reads its own copy, as a request does

    def act() -> None:
        s = decode(text)
        send = actions.SetQueue(s.economy.orders.queue, False)
        if not isinstance(api.act(s, catalogue, s.economy.time + 5, send, s.actions), api.Done):
            raise NothingMeasured(f"the action on {town.name} was refused")

    def view() -> None:
        if not api.view(decode(text), catalogue).cards:
            raise NothingMeasured(f"the view of {town.name} holds no cards")

    act()
    view()
    found = {"act": counted(act), "view": counted(view)}
    if not all(found.values()):
        raise NothingMeasured(f"no calls counted under {GAME}")
    return found


def problems(found: dict[str, int], held: dict[str, int]) -> list[str]:
    if found.keys() != held.keys():
        raise NothingMeasured(f"{HELD.name} holds {sorted(held)}, measured {sorted(found)}")
    return [f"{name}: {calls} calls, held {held[name]}: " +
            ("over, make it do less" if calls > held[name] else "stale, lower the held count")
            for name, calls in found.items() if not held[name] * STALE_UNDER <= calls <= held[name]]


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m tools.view_calls")
    parser.add_argument("--town", type=Path, help="count this town instead, holding nothing")
    args = parser.parse_args()
    t0 = time.monotonic()
    print("event=view_calls.start", flush=True)
    try:
        found = measure(args.town or TOWN)
        held: dict[str, int] = {} if args.town else json.loads(HELD.read_text())
        wrong = [] if args.town else problems(found, held)
    except NothingMeasured as ex:
        print(f"event=view_calls.nothing_measured why=\"{ex}\"", file=sys.stderr)
        return 2
    for name, calls in found.items():
        print(f"event=view_calls.count what={name} calls={calls} held={held.get(name, 'none')}")
    for line in wrong:
        print(f"event=view_calls.failed why=\"{line}\"", file=sys.stderr)
    print(f"event=view_calls.end failed={len(wrong)} took_s={time.monotonic() - t0:.1f}")
    return int(bool(wrong))


if __name__ == "__main__":
    sys.exit(main())
