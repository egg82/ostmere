"""A role's poses key on their own ids, never a lane: the cast (app/ashfall_app/rules/casts.py) picks a lane from the save's
history and unlocks `<role>_<lane>`, so while a role's pose shows, each lane it could be takes that person from every
other pose they stand in.

Story spoilers: never shown to the owner."""
from __future__ import annotations

from collections.abc import Iterable

from cast import people_day, people_hall

OTHER_POSES: dict[str, tuple[str, ...]] = {
    "n2": ("figure_n2_guarding",), "n13": ("figure_n13_outside_ring",), "n23": ("figure_n23_at_hall_door",),
}
"""Poses a candidate stands in by day that neither the fire's idle table nor the work table names."""


def poses_of(lane: str) -> tuple[str, ...]:
    """Every pose the lane's person stands in outside a moment: idle at the fire, at their work, with their crew."""
    work = people_day.AT_WORK.get(lane)
    at_work = (people_day.layer_id(lane), *((work.crew,) if work.crew else ())) if work else ()
    return (*people_hall.IDLE.get(lane, ()), *OTHER_POSES.get(lane, ()), *at_work)


def step_aside(role: str, lanes: Iterable[str], moments: Iterable[str]) -> dict[str, tuple[str, ...]]:
    """A step-aside table: each of the candidates' poses gives way while any of `moments` holds for the one cast."""
    out: dict[str, tuple[str, ...]] = {}
    for lane in lanes:
        for layer_id in poses_of(lane):
            out[layer_id] = (*out.get(layer_id, ()), *(f"feature:{role}_{lane}&{m}" for m in moments))
    return out
