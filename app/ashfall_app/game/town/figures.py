"""Who stands where in a picture (SC59): each person's first record that holds, one side of it, and a seat at its spot."""
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from enum import Enum
from ...design.conditions import Cases, Facts
from ...design.evaluate import first
from ...design.ids import PersonId
from ...design.records import Screen
from ...design.sides import TOWN, parts, point, told
from ..drawn import FigureView


FIELDLESS = frozenset({"follows", "work"})
"""Spots that need a field the sheets don't have yet (questions 361 and 362): nobody is drawn there until they do."""


class Lost(Enum):
    """Why somebody whose record puts them somewhere can't be drawn."""

    NOWHERE = "nothing gives a spot or a pose"
    NO_ROW = "no pose row"
    WAITS = "waits for a field"


@dataclass(frozen=True)
class Stand:
    """Where one side of somebody's record puts them, and how: `pose` is the state that shows it."""

    spot: str
    piece: str
    pose: str


@dataclass(frozen=True)
class Seated:
    figures: tuple[FigureView, ...]
    unseated: tuple[tuple[PersonId, str], ...]
    """Whose spot had no seat left, with the spot."""


def read(records: Sequence[Screen], at: int, side: str, field: str, facts: Facts) -> str | None:
    """The `spot` or `pose` of one side of the record at `at`, `before` followed down."""
    below, own = told(records[at], side, field)
    if below is None:
        return first(own, facts.holds)
    for down in range(at + 1, len(records)):
        if facts.holds(records[down].when):
            return read(records, down, below, field, facts)
    return None


def _seats(spot: Screen) -> tuple[tuple[int, int], ...]:
    (x, y), (dx, dy) = point(spot.fields["at"]), point(spot.fields.get("row"))
    return tuple((x + n * dx, y + n * dy) for n in range(int(str(spot.fields["holds"]))))


def states_of(poses: Sequence[Screen]) -> dict[tuple[str, str], str | None]:
    """The state that shows each piece's pose. None: a pose nobody is drawn in."""
    return {(p.id, str(p.fields["pose"])): None if p.fields["fit"] == "unseen" else str(p.fields["state"]) for p in poses}


def stands(person: PersonId, records: Sequence[Screen], side: str, facts: Facts, pictured: Collection[str],
           states: Mapping[tuple[str, str], str | None]) -> Stand | Lost | None:
    """From their first record that holds; `pictured` are the spots that are in a picture. None: that side draws nobody."""
    at = next((n for n, record in enumerate(records) if facts.holds(record.when)), None)
    if at is None or not parts(records[at].fields.get(side)):
        return None
    spot = read(records, at, side, "spot", facts)
    if spot is None:
        return Lost.NOWHERE
    if spot in FIELDLESS:
        return Lost.WAITS
    if spot not in pictured:
        return None
    pose = read(records, at, side, "pose", facts)
    if pose is None:
        return Lost.NOWHERE
    piece = str(records[at].fields.get("piece") or person)
    if (piece, pose) not in states:
        return Lost.NO_ROW
    state = states[(piece, pose)]
    return None if state is None else Stand(spot, piece, state)


def standing(roster: dict[PersonId, Cases[bool]], facts: Facts, side: str, people: Sequence[Screen],
             spots: Sequence[Screen], poses: Sequence[Screen]) -> dict[PersonId, Stand | Lost]:
    """Everybody whose record puts them somewhere, in the roster's order. Somebody away isn't in a picture of the town."""
    theirs: dict[PersonId, list[Screen]] = {person: [] for person in roster}
    for record in people:
        theirs[PersonId(record.id)].append(record)
    pictured = {spot.id: spot.fields["picture"] for spot in spots if spot.fields["picture"] is not None}
    states = states_of(poses)
    out: dict[PersonId, Stand | Lost] = {}
    for person, records in theirs.items():
        got = stands(person, records, side, facts, pictured, states)
        if got is None or isinstance(got, Stand) and pictured[got.spot] in TOWN and not first(roster[person], facts.holds):
            continue
        out[person] = got
    return out


def seated(everyone: Mapping[PersonId, Stand | Lost], picture: str, scene: Collection[PersonId],
           spots: Sequence[Screen]) -> Seated:
    """Whoever is in the scene is seated first, then the rest in the order given. A seat is taken once, so a row counted
    from another's other end gets what that one has left."""
    places = {spot.id: _seats(spot) for spot in spots if spot.fields["picture"] == picture}
    taken: set[tuple[int, int]] = set()
    figures: list[FigureView] = []
    unseated: list[tuple[PersonId, str]] = []
    for person, got in sorted(everyone.items(), key=lambda one: one[0] not in scene):
        if not isinstance(got, Stand) or got.spot not in places:
            continue
        seat = next((s for s in places[got.spot] if s not in taken), None)
        if seat is None:
            unseated.append((person, got.spot))
            continue
        taken.add(seat)
        figures.append(FigureView(person, got.piece, got.pose, *seat))
    return Seated(tuple(sorted(figures, key=lambda f: (f.y, f.x))), tuple(unseated))
