"""Where there is ash in the air of a picture (rulings 526, 542): over the parts of it that are out of doors, while its `ash` holds."""
from ...design.conditions import Facts
from ...design.records import Screen
from ...design.sides import listed
from ..drawn import BoxView
from .pieces import is_condition


def ash_over(record: Screen, facts: Facts, size: tuple[int, int]) -> tuple[BoxView, ...]:
    when = record.fields.get("ash")
    if not is_condition(when) or not facts.holds(when):
        return ()
    boxes = listed(record.fields.get("ash_over"))
    return tuple(_box(b) for b in boxes) or (BoxView(0, 0, *size),)


def _box(value: object) -> BoxView:
    left, top, right, bottom = (int(str(n)) for n in listed(value))
    return BoxView(left, top, right, bottom)
