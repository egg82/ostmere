"""Where the light stops on the cold road (EN163), numbered from the gate."""
from ..conditions import Fact, Facts
from ..ids import StateId

NEAR, FAR = 4, 12
"""The last lamp of each road."""
STOPPED = StateId("kept:lamp_stopped")
"""No state of the sheets: the lamp where the light stopped, 0 for the gate, which the game keeps beside `light_far` as that is
fixed. A save that was past that before it was kept has none."""


def count(facts: Facts, state: str) -> int:
    n = facts.value((Fact.STATE, state))
    return n if isinstance(n, int) else 0


def stops_at(facts: Facts, near_road: bool) -> int:
    """For the answer given, or carried if none is. Nobody is carried past a lamp where it is left or fed."""
    road = facts.value((Fact.STATE, "o_cold_road"))
    if near_road:
        last, dark, passed = NEAR, count(facts, "near_dark"), count(facts, "near_pass")
    else:
        last, passed = FAR, count(facts, "far_pass")
        dark = count(facts, "feed_left" if road == "feed" else "far_tonight")
    return min(last, last - dark + (0 if road in ("stop", "feed") else passed))
