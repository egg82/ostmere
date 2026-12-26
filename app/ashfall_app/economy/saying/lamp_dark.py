"""The `game:` names of the dark lamps on the cold road (EN163), numbered from the gate."""
from collections.abc import Callable, Mapping
from fractions import Fraction

from ...design.conditions import Fact
from ...design.facts import KeptFacts
from ...design.saying.sums import Answer, NoNumber
from ...design.saying.words import SAID
from .asked import TownAsked

NEAR, FAR = 4, 12
"""The last lamp of each road."""
NAMED = frozenset({1, 2, 3, 4, 10, 11})
"""The lamps that go by a name under `lamps_called=maud`. No sheet has the names as data, so these can't be said yet."""


def _count(facts: KeptFacts, state: str) -> int:
    n = facts.value((Fact.STATE, state))
    return n if isinstance(n, int) else 0


def _number(facts: KeptFacts, lamp: int) -> str:
    if lamp in NAMED and facts.value((Fact.STATE, "lamps_called")) == "maud":
        raise NoNumber(f"lamp {lamp} goes by a name")
    return SAID["ordinal"](Fraction(lamp))


def _listed(far_state: str) -> Callable[[TownAsked], Answer]:
    def listed(town: TownAsked) -> str:
        facts = town.facts
        assert isinstance(facts, KeptFacts)
        near, far = _count(facts, "near_dark"), _count(facts, far_state)
        found = [f"the {_number(facts, lamp)}" for lamp in (*range(NEAR + 1 - near, NEAR + 1), *range(FAR + 1 - far, FAR + 1))]
        if not found:
            raise NoNumber("no lamp is dark")
        return f"{', '.join(found[:-1])} and {found[-1]}" if len(found) > 1 else found[0]
    return listed


def _stops(facts: KeptFacts, near_road: bool) -> str:
    """Where the light stops on that road for the answer given, or carried if none is. Nobody is carried past a lamp where it
    is left or fed."""
    road = facts.value((Fact.STATE, "o_cold_road"))
    if near_road:
        last, dark, passed = NEAR, _count(facts, "near_dark"), _count(facts, "near_pass")
    else:
        last, passed = FAR, _count(facts, "far_pass")
        dark = _count(facts, "feed_left" if road == "feed" else "far_tonight")
    lamp = min(last, last - dark + (0 if road in ("stop", "feed") else passed))
    return f"the {_number(facts, lamp)} lamp" if lamp else "the gate"


def _last_lamp_reach(town: TownAsked) -> str:
    """The near road's while a dark lamp there stops the light: left, any does, and carried, one past those it gets by."""
    facts = town.facts
    assert isinstance(facts, KeptFacts)
    left = facts.value((Fact.STATE, "o_cold_road")) == "stop"
    return _stops(facts, _count(facts, "near_dark") > 0 and (left or not facts.value((Fact.STATE, "near_held"))))


def _last_lamp_lit(town: TownAsked) -> str:
    facts = town.facts
    assert isinstance(facts, KeptFacts)
    road = facts.value((Fact.STATE, "light_far"))
    if road not in ("near", "far"):
        raise NoNumber("the light stopped at no lamp of either road")
    return _stops(facts, road == "near")


DARK: Mapping[str, Callable[[TownAsked], Answer]] = {
    "dark_lamps_names": _listed("far_tonight"), "lamps_going_dark": _listed("far_dark"),
    "last_lamp_reach": _last_lamp_reach, "last_lamp_lit": _last_lamp_lit,
}
