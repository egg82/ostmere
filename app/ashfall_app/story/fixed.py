"""States whose rule stops for good (EN9)."""
from collections.abc import Mapping
from dataclasses import replace

from ..design.conditions import Fact, Facts, Name, Value
from ..design.ids import StateId
from ..design.records import StateDef
from ..design.saying.lamps import STOPPED, stops_at
from .state import Story


def fix(story: Story, states: Mapping[StateId, StateDef], facts: Facts) -> tuple[Story, frozenset[Name]]:
    """Keeps what each rule gives as its `fixed` first holds. To be called after every change to the save, before the next one:
    a condition that held in between and holds no longer would be missed. `facts` reads the save as it is now, and `Story.fixed` is
    its `kept`; the names that come back are to be reported to it as changed."""
    new: dict[StateId, Value] = {}
    for ident, state in states.items():
        if state.fixed is not None and ident not in story.fixed and facts.holds(state.fixed):
            value = facts.value((Fact.STATE, ident))
            assert not isinstance(value, frozenset)
            new[ident] = value
    if (light := new.get(StateId("light_far"))) in ("near", "far"):
        new[STOPPED] = stops_at(facts, light == "near")
    if not new:
        return story, frozenset()
    return replace(story, fixed={**story.fixed, **new}), frozenset((Fact.STATE, ident) for ident in new)
