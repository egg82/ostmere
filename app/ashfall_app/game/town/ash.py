"""Where there is ash in the air of a picture (ruling 526): over all that shows of it, while its `ash` holds."""
from ...design.conditions import Facts
from ...design.records import Screen
from ..drawn import BoxView
from .pieces import is_condition

PARTLY = {
    "lift_head": (BoxView(0, 0, 262, 288), BoxView(262, 0, 480, 34), BoxView(262, 160, 480, 288)),
    "gatehouse": (BoxView(0, 0, 226, 60), BoxView(0, 180, 226, 288), BoxView(226, 0, 480, 24), BoxView(226, 236, 480, 288)),
}
"""What is out of doors in the pictures that have a room in them, as their grounds are drawn. No field of pictures.jsonl says it."""


def ash_over(record: Screen, facts: Facts, size: tuple[int, int]) -> tuple[BoxView, ...]:
    when = record.fields.get("ash")
    if not is_condition(when) or not facts.holds(when):
        return ()
    return PARTLY.get(record.id, (BoxView(0, 0, *size),))
