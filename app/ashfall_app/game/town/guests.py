"""Whoever of a scene's `who` has no spot of their own in its picture (ruling 565). They are drawn in that scene's picture and
nowhere else."""
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, replace

from ...design.catalogue import Catalogue
from ...design.compile.page import WHERE
from ...design.conditions import Fact, Facts
from ...design.ids import PLAYER, PersonId, StateId
from ...design.records import PersonTarget, Screen
from ..drawn import FigureView
from .figures import SLEEPS, Stand, across, posed


@dataclass(frozen=True)
class Staged:
    who: tuple[PersonId, ...]
    seats: str | tuple[str, ...] | None = None
    """The beat's own `seats`; None: the picture's. A list: the two rows they all sit in (ruling 614)."""
    heard: tuple[PersonId, ...] = ()
    """Those of `who` who aren't drawn."""


def _is(catalogue: Catalogue, facts: Facts, person: PersonId, what: str) -> bool:
    state = StateId(WHERE.get(person, f"{person}_is"))
    return state in catalogue.states and facts.value((Fact.STATE, state)) == what


def awake(catalogue: Catalogue, facts: Facts, person: PersonId, stand: Stand) -> Stand:
    """Nobody a scene seats is drawn asleep but the hurt: they stand."""
    return stand if stand.pose not in SLEEPS or _is(catalogue, facts, person, "hurt") else replace(stand, pose="standing")


def anchor(who: Sequence[PersonId], placed: Collection[PersonId]) -> PersonId | None:
    """Whom they stand next to in the town."""
    return next((person for person in (PLAYER, *who) if person in placed), None)


def guests(catalogue: Catalogue, facts: Facts, who: Sequence[PersonId], spot: str,
           next_to: PersonId | None, own: Mapping[PersonId, Facts] = {}) -> dict[PersonId, Stand]:
    """Those of `who` who can be drawn, in its order: at `spot`, or next to `next_to`."""
    records = [s for s in catalogue.screens if s.kind == "people"]
    poses = [s for s in catalogue.screens if s.kind == "poses"]
    out: dict[PersonId, Stand] = {}
    for person in who:
        if _is(catalogue, facts, person, "dead"):
            continue
        theirs = own.get(person, facts)
        got = posed(person, [r for r in records if r.id == person], theirs, poses)
        if got is not None:
            piece, pose = got
            out[person] = awake(catalogue, theirs, person, Stand(spot, piece, pose, None if next_to is None else PersonTarget(next_to)))
    return out


def at_table(catalogue: Catalogue, facts: Facts, staged: Staged | None, spots: Sequence[Screen]) -> tuple[FigureView, ...]:
    """Everybody of the scene who is there, where its `seats` lists two rows. Otherwise nobody."""
    if staged is None or not isinstance(staged.seats, tuple):
        return ()
    who = [person for person in staged.who if person not in staged.heard]
    first_row, second_row = (next(spot for spot in spots if spot.id == name) for name in staged.seats)
    return across(guests(catalogue, facts, who, "", None), first_row, second_row)
