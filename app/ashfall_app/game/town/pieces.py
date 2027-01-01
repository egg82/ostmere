"""The buildings, props and effects in a picture (SC57, SC58)."""
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import TypeGuard

from ...design.conditions import Atom, Condition, Facts, Join, Not
from ...design.effects import Effect
from ...design.evaluate import first
from ...design.ids import EffectId, PersonId
from ...design.records import Screen
from ...design.sides import listed, words
from ..drawn import Light
from .figures import Lost, Stand, indoors


def is_condition(value: object) -> TypeGuard[Condition]:
    return isinstance(value, (Atom, Not, Join))


@dataclass(frozen=True)
class Fire:
    """Whose fire a record draws (ruling 550)."""

    rates: tuple[EffectId, ...]

    def is_out(self, facts: Facts, effects: Mapping[EffectId, Effect], out: Collection[str]) -> bool:
        """Every one of them that burns by now is out. With none burning by now there is no fire to be out."""
        burning = [name for name in self.rates if facts.holds(effects[name].when)]
        return bool(burning) and all(name in out for name in burning)


def fire_of(record: Screen) -> Fire | None:
    named = listed(record.fields.get("fire_of"))
    return Fire(tuple(EffectId(str(name)) for name in named)) if named else None


def shut_of(spots: Sequence[Screen], facts: Facts) -> frozenset[str]:
    """The spots that are indoors by now (`closed` on a spot)."""
    return frozenset(s.id for s in spots if is_condition(when := s.fields.get("closed")) and facts.holds(when))


def dark(things: Mapping[str, Screen], facts: Facts, effects: Mapping[EffectId, Effect], out: Collection[str], shut: Collection[str],
         everyone: Mapping[PersonId, Stand | Lost], unlit: Mapping[tuple[str, str], str], work: str | None, side: str) -> set[str]:
    """The things that show their `unlit` state: one whose fire is out, and a house's window with nobody inside for the night."""
    empty = set(shut) - {got.spot for got in everyone.values() if isinstance(got, Stand) and indoors(got, shut, side)}
    windows = {ident for ident, _ in unlit}
    return {ident for ident, thing in things.items() if (fire := fire_of(thing)) and fire.is_out(facts, effects, out)
            or ident in windows and spot_of(thing, facts, work) in empty}


def drawn_as(scene: Sequence[Screen], rows: Sequence[Screen]) -> list[Screen]:
    """The records, each that names no piece with the one that its row in the art's table names."""
    own = {row.id: row.fields["piece"] for row in rows if row.fields.get("piece")}
    return [r if r.fields.get("piece") or r.id not in own else replace(r, fields={**r.fields, "piece": own[r.id]}) for r in scene]


def lit_as(rows: Sequence[Screen], light: Light) -> list[Screen]:
    """The rows of the art's table as this light has them: a row may say what it draws of a `morning`, which is else its `day`."""
    return [replace(r, fields={**r.fields, "day": r.fields["morning"]}) if light is Light.MORNING and "morning" in r.fields else r
            for r in rows]


def shown(facts: Facts, side: str, scene: Sequence[Screen]) -> dict[str, Screen]:
    """By record id: from its `when` until its `until`, unless a record that holds takes it over, and only where the side has a
    drawing."""
    holding = [record for record in scene if facts.holds(record.when)]
    taken = {str(name) for record in holding for name in listed(record.fields.get("takes_over"))}
    out: dict[str, Screen] = {}
    for record in holding:
        until = record.fields.get("until")
        if record.id in taken or not record.fields.get("piece") or not record.fields.get(side) \
                or (is_condition(until) and facts.holds(until)):
            continue
        out[record.id] = record
    return out


def spot_of(record: Screen, facts: Facts, work: str | None) -> str | None:
    """A thing's own spot; it doesn't move for an `instead`."""
    named = first(words(record.fields["spot"]), facts.holds)
    return work or record.idle.get("") if named == "work" else named
