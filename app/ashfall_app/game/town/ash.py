"""The ash in the air of a picture (rulings 526, 542): over the parts of it that are out of doors, while its `ash` holds, and as much as
the season says."""
from collections.abc import Iterable

from ...design.conditions import Fact, Facts
from ...design.records import Screen, StateDef
from ...design.sides import listed
from ..drawn import BoxView
from .pieces import is_condition

OPENING = 1
"""What falls in the opening, by which the rest is counted."""


def ash_in(record: Screen, facts: Facts, size: tuple[int, int], states: Iterable[StateDef]) -> tuple[tuple[BoxView, ...], int]:
    """Where it is, and how much."""
    when = record.fields.get("ash")
    amount = _amount(facts, states) if is_condition(when) and facts.holds(when) else 0
    if amount == 0:
        return (), 0
    return tuple(_box(b) for b in listed(record.fields.get("ash_over"))) or (BoxView(0, 0, *size),), amount


def _amount(facts: Facts, states: Iterable[StateDef]) -> int:
    said = next((s for s in states if s.ash), None)
    now = facts.value((Fact.STATE, said.id)) if said else None
    return said.ash.get(now, OPENING) if said and isinstance(now, str) else OPENING


def _box(value: object) -> BoxView:
    left, top, right, bottom = (int(str(n)) for n in listed(value))
    return BoxView(left, top, right, bottom)
