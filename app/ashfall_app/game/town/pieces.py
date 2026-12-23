"""The buildings, props and effects in a picture (SC57, SC58)."""
from collections.abc import Sequence
from dataclasses import replace
from typing import TypeGuard

from ...design.conditions import Atom, Condition, Facts, Join, Not
from ...design.evaluate import first
from ...design.records import Screen
from ...design.sides import listed, words


def _is_condition(value: object) -> TypeGuard[Condition]:
    return isinstance(value, (Atom, Not, Join))


def drawn_as(scene: Sequence[Screen], rows: Sequence[Screen]) -> list[Screen]:
    """The records, each that names no piece with the one that its row in the art's table names."""
    own = {row.id: row.fields["piece"] for row in rows if row.fields.get("piece")}
    return [r if r.fields.get("piece") or r.id not in own else replace(r, fields={**r.fields, "piece": own[r.id]}) for r in scene]


def shown(facts: Facts, side: str, scene: Sequence[Screen]) -> dict[str, Screen]:
    """By record id: from its `when` until its `until`, unless a record that holds takes it over, and only where the side has a
    drawing."""
    holding = [record for record in scene if facts.holds(record.when)]
    taken = {str(name) for record in holding for name in listed(record.fields.get("takes_over"))}
    out: dict[str, Screen] = {}
    for record in holding:
        until = record.fields.get("until")
        if record.id in taken or not record.fields.get("piece") or not record.fields.get(side) \
                or (_is_condition(until) and facts.holds(until)):
            continue
        out[record.id] = record
    return out


def spot_of(record: Screen, facts: Facts, work: str | None) -> str | None:
    """A thing's own spot; it doesn't move for an `instead`."""
    named = first(words(record.fields["spot"]), facts.holds)
    return work or record.idle.get("") if named == "work" else named
