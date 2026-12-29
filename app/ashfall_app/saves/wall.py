"""The wall clock's part in a save: what game time it is, and how long one request may spend getting there."""
import time
from collections.abc import Callable
from datetime import datetime

BUDGET_S = 3.0
"""Wall seconds one request may spend advancing: well under the gateway's 30 s, and short enough not to hold other
requests behind it in the pod's one process for long."""


def game_now(started_at: datetime, now: datetime, floor: int) -> int:
    return max(floor, int((now - started_at).total_seconds()))


def wall_budget() -> Callable[[], bool]:
    """A stop that says True once BUDGET_S of wall time has passed since it was made."""
    end = time.perf_counter() + BUDGET_S
    return lambda: time.perf_counter() >= end
