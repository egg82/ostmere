"""Whoever of a scene's `who` has no spot of their own in its picture (ruling 565). They are drawn in that scene's picture and
nowhere else."""
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field, replace

from ...design.catalogue import Catalogue
from ...design.compile.page import WHERE
from ...design.conditions import Fact, Facts
from ...design.evaluate import first
from ...design.ids import PLAYER, PersonId, StateId
from ...design.records import PersonTarget, Screen
from ..drawn import FigureView
from .figures import SLEEPS, Lost, Stand, across, posed, states_of
from .pieces import drawn_as, shown


@dataclass(frozen=True)
class Staged:
    who: tuple[PersonId, ...]
    seats: str | tuple[str, ...] | None = None
    """The beat's own `seats`; None: the picture's. A list: the two rows they all sit in (ruling 614)."""
    heard: tuple[PersonId, ...] = ()
    """Those of `who` who aren't drawn."""
    stands: Mapping[str, tuple[str, str | None]] = field(default_factory=dict[str, tuple[str, str | None]])
    """The beat's `stands`."""


def _is(catalogue: Catalogue, facts: Facts, person: PersonId, what: str) -> bool:
    state = StateId(WHERE.get(person, f"{person}_is"))
    return state in catalogue.states and facts.value((Fact.STATE, state)) == what


def sleeps(catalogue: Catalogue, facts: Facts, person: PersonId, stand: object) -> bool:
    """Drawn asleep, which nobody of a scene is but the hurt (ruling 1127): the player is where an idle day has
    them, and the others are guests."""
    return isinstance(stand, Stand) and stand.pose in SLEEPS and not _is(catalogue, facts, person, "hurt")


def awake(stands: Sequence[object], at: Mapping[str, tuple[int, int]], inside: Callable[[int, int], bool]) -> Stand | None:
    """The first of these that is at a spot in view, up from their sleep."""
    got = next((s for s in stands if isinstance(s, Stand) and s.spot in at and inside(*at[s.spot])), None)
    return replace(got, pose="standing") if got is not None and got.pose in SLEEPS else got


def anchor(who: Sequence[PersonId], placed: Collection[PersonId]) -> PersonId | None:
    """Whom they stand next to in the town."""
    return next((person for person in (PLAYER, *who) if person in placed), None)


def guests(catalogue: Catalogue, facts: Facts, who: Sequence[PersonId], spot: str,
           next_to: PersonId | None, own: Mapping[PersonId, Facts] = {}, up: Collection[PersonId] = ()) -> dict[PersonId, Stand]:
    """Those of `who` who can be drawn, in its order: at `spot`, or next to `next_to`. Those `up` from their sleep only stand."""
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
            stand = Stand(spot, piece, pose, None if next_to is None else PersonTarget(next_to))
            out[person] = replace(stand, pose="standing") if person in up or sleeps(catalogue, theirs, person, stand) else stand
    return out


def set_out(catalogue: Catalogue, facts: Facts, staged: Staged | None, own: Mapping[PersonId, Facts],
            everyone: dict[PersonId, Stand | Lost], side: str, rows: list[Screen]) -> tuple[list[Screen], dict[str, Screen]]:
    """The art's rows and the things that show. Whoever or whatever the beat's `stands` names is put at its spot, in
    `everyone` for a person, whatever their record says. A pose it leaves out stays the record's."""
    things = shown(facts, side, drawn_as([s for s in catalogue.screens if s.kind == "scene"], rows))
    if staged is None:
        return rows, things
    states = states_of([s for s in catalogue.screens if s.kind == "poses"])
    for name, (spot, pose) in staged.stands.items():
        person = PersonId(name)
        if person in staged.who:
            got = everyone.get(person)
            if not isinstance(got, Stand):
                got = guests(catalogue, facts, [person], spot, None, own).get(person)
            if got is not None:
                state = got.pose if pose is None else first(states[(got.piece, pose)], own.get(person, facts).holds)
                everyone[person] = replace(got, spot=spot, pose=state or got.pose, beside=None, at_work=False)
        elif name in things:
            things[name] = replace(things[name], fields={**things[name].fields, "spot": spot})
            state = None if pose is None else first(states[(str(things[name].fields["piece"]), pose)], facts.holds)
            sides = {} if state is None else {"day": state, "night": state}
            rows = [replace(r, fields={**{k: v for k, v in r.fields.items() if not k.endswith("foot")}, **sides})
                    if r.id == name and r.kind == "scenes" else r for r in rows]
    return rows, things


def at_table(catalogue: Catalogue, facts: Facts, staged: Staged | None, spots: Sequence[Screen]) -> tuple[FigureView, ...]:
    """Everybody of the scene who is there, where its `seats` lists two rows. Otherwise nobody."""
    if staged is None or not isinstance(staged.seats, tuple):
        return ()
    who = [person for person in staged.who if person not in staged.heard]
    first_row, second_row = (next(spot for spot in spots if spot.id == name) for name in staged.seats)
    return across(guests(catalogue, facts, who, "", None), first_row, second_row)
