"""Each of day one's invariant checks on a played route (docs/design/sim-invariants.md): the story lands in order, every
rate-raising step is queueable before it is ready, and every time the page draws comes true."""
from collections.abc import Callable
from functools import cache

from tests.dayone.checks import checks, promises
from tests.dayone.player.player import DayOnePlayer
from tests.dayone.player.policy import QUEUEABLE
from tests.dayone.player.routes import REPORTED, TOOL_USERS, day

CHECKS: dict[str, Callable[[str, DayOnePlayer], list[str]]] = {
    "reaches_b3": lambda name, p: [] if name in REPORTED else _reaches_b3(p),
    "story_order": lambda name, p: story_problems(name, p.landed_at),
    "queueable": lambda name, p: _queueable(p) if name in TOOL_USERS else [],
    "promises": lambda _, p: promises.promise_problems(p),
}


def story_problems(name: str, landed_at: dict[str, int]) -> list[str]:
    """checks.story_order, every beat required to land on every route but the reported ones."""
    return checks.story_order(landed_at, name not in REPORTED)


def _reaches_b3(p: DayOnePlayer) -> list[str]:
    """B3 is seen within the route's horizon (the end of its last visit). Held on every route but the reported ones
    (routes.REPORTED)."""
    if "B3" in p.seen_at:
        return []
    assert p.end_at is not None
    return [f"B3 not seen by {(p.save.time - p.end_at) / 3600:.1f} h ({len(p.visits)} visits)"]


def _queueable(p: DayOnePlayer) -> list[str]:
    assert p.end_at is not None
    return checks.boosts_shown_unready((v for _, v in p.history), {v.start for v in p.visits if v.gap > 0},
                                       p.end_at, QUEUEABLE)


@cache
def verdicts(name: str, seed: int = 0) -> dict[str, list[str]]:
    """Every check's problems on one played route (routes.day)."""
    p = day(name, seed)
    return {check: run(name, p) for check, run in CHECKS.items()}
