"""The `game:` names of the dark lamps on the cold road (EN163), numbered from the gate."""
from collections.abc import Callable, Mapping
from fractions import Fraction

from ...design.conditions import Fact
from ...design.facts import KeptFacts
from ...design.saying.lamps import FAR, NEAR, STOPPED, count, stops_at
from ...design.saying.sums import Answer, NoNumber
from ...design.saying.words import SAID
from .asked import TownAsked


def lamp_said(town: TownAsked, lamp: int, noun: str = "") -> str:
    """By its name alone under `lamps_called=maud`, if ui-words has a `lamp_name` for it, and by its number if not."""
    name = town.catalogue.called.get(f"value:lamp_name={lamp}") if town.facts.value((Fact.STATE, "lamps_called")) == "maud" else None
    return name or f"the {SAID['ordinal'](Fraction(lamp))}{noun}"


def _listed(far_state: str) -> Callable[[TownAsked], Answer]:
    def listed(town: TownAsked) -> str:
        facts = town.facts
        assert isinstance(facts, KeptFacts)
        near, far = count(facts, "near_dark"), count(facts, far_state)
        found = [lamp_said(town, lamp) for lamp in (*range(NEAR + 1 - near, NEAR + 1), *range(FAR + 1 - far, FAR + 1))]
        if not found:
            raise NoNumber("no lamp is dark")
        return f"{', '.join(found[:-1])} and {found[-1]}" if len(found) > 1 else found[0]
    return listed


def _stops(town: TownAsked, lamp: int) -> str:
    return lamp_said(town, lamp, " lamp") if lamp else "the gate"


def _last_lamp_reach(town: TownAsked) -> str:
    """The near road's while a dark lamp there stops the light: left, any does, and carried, one past those it gets by."""
    facts = town.facts
    assert isinstance(facts, KeptFacts)
    left = facts.value((Fact.STATE, "o_cold_road")) == "stop"
    return _stops(town, stops_at(facts, count(facts, "near_dark") > 0 and (left or not facts.value((Fact.STATE, "near_held")))))


def _last_lamp_lit(town: TownAsked) -> str:
    facts = town.facts
    assert isinstance(facts, KeptFacts)
    road = facts.value((Fact.STATE, "light_far"))
    if road not in ("near", "far"):
        raise NoNumber("the light stopped at no lamp of either road")
    kept = facts.value((Fact.STATE, STOPPED))
    return _stops(town, kept if isinstance(kept, int) else stops_at(facts, road == "near"))


DARK: Mapping[str, Callable[[TownAsked], Answer]] = {
    "dark_lamps_names": _listed("far_tonight"), "lamps_going_dark": _listed("far_dark"),
    "last_lamp_reach": _last_lamp_reach, "last_lamp_lit": _last_lamp_lit,
}
