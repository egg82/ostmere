"""The buildings, props and effects in a picture (SC57, SC58)."""
from collections.abc import Sequence
from typing import TypeGuard

from ...design.conditions import Atom, Condition, Facts, Join, Not
from ...design.evaluate import first
from ...design.records import Screen
from ...design.sides import listed, point, words
from ..drawn import PieceView


def _is_condition(value: object) -> TypeGuard[Condition]:
    return isinstance(value, (Atom, Not, Join))


def pieces(facts: Facts, picture: str, side: str, scene: Sequence[Screen], spots: Sequence[Screen]) -> tuple[PieceView, ...]:
    """From its `when` until its `until`, unless a record that holds takes it over, and only where the side has a drawing."""
    at = {spot.id: point(spot.fields["at"]) for spot in spots if spot.fields["picture"] == picture}
    holding = [record for record in scene if facts.holds(record.when)]
    taken = {str(name) for record in holding for name in listed(record.fields.get("takes_over"))}
    out: list[PieceView] = []
    for record in holding:
        until = record.fields.get("until")
        piece = record.fields.get("piece")
        if record.id in taken or not piece or not record.fields.get(side) or (_is_condition(until) and facts.holds(until)):
            continue
        named = first(words(record.fields["spot"]), facts.holds)
        if named in at:
            out.append(PieceView(str(piece), *at[named]))
    return tuple(sorted(out, key=lambda p: (p.y, p.x)))
