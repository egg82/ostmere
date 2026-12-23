"""Who stands where in a picture (SC59): each person's first record that holds, one side of it, and a seat at its spot."""
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from ...design.conditions import Cases, Facts
from ...design.evaluate import first
from ...design.ids import PersonId
from ...design.records import Screen
from ...design.sides import TOWN, point, told
from ..drawn import FigureView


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


def seated(roster: dict[PersonId, Cases[bool]], facts: Facts, picture: str, side: str, scene: Collection[PersonId],
           people: Sequence[Screen], spots: Sequence[Screen], poses: Sequence[Screen]) -> Seated:
    """Whoever is in the scene is seated first, then the rest in the roster's order. A seat is taken once, so a row counted
    from another's other end gets what that one has left."""
    theirs: dict[PersonId, list[Screen]] = {person: [] for person in roster}
    for record in people:
        theirs[PersonId(record.id)].append(record)
    places = {spot.id: _seats(spot) for spot in spots if spot.fields["picture"] == picture}
    states = {(p.id, p.fields["pose"]): str(p.fields["state"]) for p in poses if p.fields["fit"] != "unseen"}
    taken: set[tuple[int, int]] = set()
    figures: list[FigureView] = []
    unseated: list[tuple[PersonId, str]] = []
    for person in sorted(theirs, key=lambda p: p not in scene):
        records = theirs[person]
        if picture in TOWN and not first(roster[person], facts.holds):
            continue
        at = next((n for n, record in enumerate(records) if facts.holds(record.when)), None)
        if at is None:
            continue
        spot = read(records, at, side, "spot", facts)
        if spot is None or spot not in places:
            continue
        piece = str(records[at].fields.get("piece") or person)
        pose = states.get((piece, read(records, at, side, "pose", facts)))
        if pose is None:
            continue
        seat = next((s for s in places[spot] if s not in taken), None)
        if seat is None:
            unseated.append((person, spot))
            continue
        taken.add(seat)
        figures.append(FigureView(person, piece, pose, *seat))
    return Seated(tuple(sorted(figures, key=lambda f: (f.y, f.x))), tuple(unseated))
