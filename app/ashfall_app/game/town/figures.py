"""Who stands where in a picture (SC59): each person's first record that holds, one side of it, and a seat at its spot."""
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass
from enum import Enum
from ...design.catalogue import Catalogue
from ...design.until_change.same import Same
from ...design.compile.page import WHERE
from ...design.conditions import ALWAYS, Case, Cases, Facts
from ...design.evaluate import first
from ...design.ids import PersonId, StateId
from ...design.records import Company, Screen
from ...design.sides import TOWN, listed, parts, point, seats_of, told, words
from ..drawn import FigureView, Layer


type States = Mapping[tuple[str, str], Cases[str]]
ASLEEP = "asleep"
"""The state of every figure that lies asleep on the ground."""
SLEEPS = frozenset({ASLEEP, "asleep_side", "asleep_sitting", "bound_arm_asleep", "bound_foot_asleep"})
"""The pose table's drawings of somebody asleep. `covered` is left out: it also lies over somebody ill."""
LIES = SLEEPS | {"first_lying"}
"""Those of somebody whose hands have nothing to do by night: asleep, or where the player first lay."""
LYING = SLEEPS - {"asleep_sitting"} | {"asleep_bare", "covered", "lying", "bound_arm_lying", "bound_foot_lying", "bound_hand_lying",
                                       "propped", "bound_arm_propped", "bound_foot_propped"}
"""The pose table's drawings that are as wide as a bed. `first_lying`, the opening's own, is no wider than somebody sitting."""


class Lost(Enum):
    """Why somebody whose record puts them somewhere can't be drawn."""

    NOWHERE = "nothing gives a spot or a pose"
    NO_ROW = "no pose row"


@dataclass(frozen=True)
class Stand:
    """Where one side of somebody's record puts them, and how: `pose` is the state that shows it."""

    spot: str
    piece: str
    pose: str
    beside: Company | None = None
    """Set for a spot of `follows`: they are drawn next to it (company.py)."""
    at_work: bool = False
    """The spot is that of the card in their hands: with no seat left there, they stand next to it."""


@dataclass(frozen=True)
class Seated:
    figures: tuple[FigureView, ...]
    unseated: tuple[tuple[PersonId, str], ...]
    """Whose spot had no seat left, with the spot."""
    crowded: Mapping[PersonId, Stand]
    """The same for those at work, who are drawn next to it."""


def _read(records: Sequence[Screen], at: int, side: str, field: str, facts: Facts) -> tuple[str, int, str] | None:
    """The `spot` or `pose` of one side of the record at `at`, `before` followed down, with the record and side that say it."""
    below, own = told(records[at], side, field)
    if below is None:
        said = first(own, facts.holds)
        return None if said is None else (said, at, side)
    for down in range(at + 1, len(records)):
        if facts.holds(records[down].when):
            return _read(records, down, below, field, facts)
    return None


def moved(spot: str, instead: Mapping[str, Cases[str]], facts: Facts) -> str:
    """Where somebody who would be at `spot` goes (`instead` on a spot), the new spot's own read too. The sheets' chains end."""
    to = first(instead.get(spot, ()), facts.holds)
    return spot if to is None else moved(to, instead, facts)


_STATES = Same[States](keeps=4)


def states_of(rows: Sequence[Screen]) -> States:
    """The art's two tables, read one way: the state for each piece's pose (`poses`), and for each side of a scene record
    (`scenes`). No case that holds: nothing is drawn. A row for a list of pieces lists a state for each, and the second on are
    under the side's name with its number. Nobody changes `rows`, which the catalogue's are read from once."""
    return _STATES.of(rows, lambda: _states_of(rows))


def _states_of(rows: Sequence[Screen]) -> States:
    return {(r.id, str(r.fields["pose"])): words(r.fields["state"]) for r in rows if r.kind == "poses"} | {
        (r.id, f"{side}.{n}" if n else side): words(state) for r in rows if r.kind == "scenes" for side in ("day", "night")
        for n, state in enumerate(each(r.fields[side]))}


def each(value: object) -> tuple[object, ...]:
    """A list of words, or of lists of cases, is one for each piece. A word, or a list of cases, is for the one piece."""
    several = listed(value)
    return several if several and all(isinstance(s, (str, tuple)) for s in several) else (value,)


def feet_of(rows: Sequence[Screen], side: str, picture: str) -> dict[str, tuple[int, int]]:
    """Where the rows of `scenes` put a drawing that doesn't stand on its record's spot; for one that follows, how far off it keeps.
    A row's `day_foot` is used instead on its day side, and before either its `hall_foot` in the hall's picture."""
    return {r.id: point(r.fields.get(f"{picture}_foot") or r.fields.get(f"{side}_foot") or r.fields["foot"]) for r in rows if r.fields.get("foot")}


def corners(box: object) -> tuple[int, int, int, int]:
    left, top, right, bottom = (int(str(n)) for n in listed(box))
    return left, top, right, bottom


def abed_of(poses: Sequence[Screen]) -> dict[tuple[str, str], str]:
    """By a piece and a state that sleeps: the state it shows on a bed that is in the picture (`abed` on a pose's row)."""
    return {(r.id, str(r.fields["state"])): str(r.fields["abed"]) for r in poses if "abed" in r.fields}


def beds_of(rows: Sequence[Screen], things: Collection[str]) -> dict[str, tuple[int, int, int]]:
    """By a spot: where the feet are of whoever sleeps there first, while a thing that is shown is their bed (`lies` on its row),
    and how far right of their own the spot's other seats then are, to be clear of it."""
    lies = [parts(r.fields["lies"]) for r in rows if r.id in things and "lies" in r.fields]
    return {str(bed["spot"]): (*point(bed["at"]), int(str(bed["past"]))) for bed in lies}


def grounds_of(spots: Sequence[Screen]) -> dict[str, tuple[int, int]]:
    """The bottom middle of each spot that says what ground it covers (ruling 539)."""
    return {s.id: ((left + right) // 2, bottom) for s in spots if s.fields.get("box") for left, _, right, bottom in [corners(s.fields["box"])]}


def layers_of(rows: Sequence[Screen]) -> dict[str, tuple[Layer, ...]]:
    """What the rows of `scenes` lay their drawings with, where one doesn't stand."""
    return {r.id: tuple(Layer(layer) for layer in each(r.fields["layer"])) for r in rows if "layer" in r.fields}


def over_of(rows: Sequence[Screen]) -> frozenset[str]:
    """The rows of `scenes` whose drawing lies on what stands where it does, so it is drawn after that."""
    return frozenset(r.id for r in rows if r.fields.get("over"))


def unlit_of(rows: Sequence[Screen]) -> dict[tuple[str, str], str]:
    """By a row of `scenes` and a state of its drawing: the state it shows while its fire is out."""
    return {(r.id, str(lit)): str(cold) for r in rows for lit, cold in parts(r.fields.get("unlit")).items()}


def sprite(person: PersonId, record: Screen) -> str:
    """The piece that one of their records draws them as."""
    return str(record.fields.get("piece") or person)


def looks_of(screens: Sequence[Screen]) -> tuple[dict[str, list[Screen]], frozenset[str]]:
    """What `face_of` reads: each one's records, and every piece with a pose row."""
    records: dict[str, list[Screen]] = {}
    for s in screens:
        if s.kind == "people":
            records.setdefault(s.id, []).append(s)
    return records, frozenset(s.id for s in screens if s.kind == "poses")


def face_of(person: PersonId, records: Sequence[Screen], drawn: Collection[str], facts: Facts) -> str | None:
    """The piece whose face they have now: that of their first record that holds, as a picture has them. Where that one draws
    nobody and there is no figure by their own name, any that the records give. `drawn` is every piece with a pose row."""
    now = next((sprite(person, record) for record in records if facts.holds(record.when)), person)
    return next((piece for piece in (now, *(sprite(person, record) for record in records)) if piece in drawn), None)


def stands(person: PersonId, records: Sequence[Screen], side: str, facts: Facts, spots: Mapping[str, Screen],
           instead: Mapping[str, Cases[str]], states: States, work: str | None) -> Stand | Lost | None:
    """From their first record that holds. `work` is the spot of the card in their hands, None with none. None: that side draws
    nobody in any picture."""
    at = next((n for n, record in enumerate(records) if facts.holds(record.when)), None)
    if at is None or not parts(records[at].fields.get(side)):
        return None
    where = _read(records, at, side, "spot", facts)
    if where is None:
        return Lost.NOWHERE
    spot, says, its_side = where
    beside, at_work = None, False
    if spot == "follows":
        beside = records[says].goes_with[its_side]
    else:
        if spot == "work":
            spot, at_work = work or records[says].idle.get(its_side), work is not None
            if spot is None:
                return None
        spot = moved(spot, instead, facts)
        if spots[spot].fields["picture"] is None:
            return None
    pose = _read(records, at, side, "pose", facts)
    if pose is None:
        return Lost.NOWHERE
    piece = sprite(person, records[at])
    if (piece, pose[0]) not in states:
        return Lost.NO_ROW
    state = first(states[(piece, pose[0])], facts.holds)
    return None if state is None else Stand(spot, piece, state, beside, at_work)


def posed(person: PersonId, records: Sequence[Screen], facts: Facts,
          poses: Sequence[Screen]) -> tuple[str, str] | None:
    """The piece and the state of somebody who stands where no record of theirs puts them: by their first record that holds,
    their day's pose, since they are awake for the scene, or their night's where the day draws nobody."""
    at = next((n for n, record in enumerate(records) if facts.holds(record.when)), None)
    if at is None:
        return None
    its = next((s for s in ("day", "night") if parts(records[at].fields.get(s))), None)
    pose = None if its is None else _read(records, at, its, "pose", facts)
    if pose is None:
        return None
    states, piece = states_of(poses), sprite(person, records[at])
    state = first(states.get((piece, pose[0]), ()), facts.holds)
    return None if state is None else (piece, state)


def whereabouts(catalogue: Catalogue) -> dict[PersonId, Cases[bool]]:
    """Whom the drawing takes to be in town, which isn't whom the roster counts: what a person's own state says, and with no
    such state they are wherever their records put them."""
    return {person: cases if StateId(WHERE.get(person, f"{person}_is")) in catalogue.states else (Case(ALWAYS, True),)
            for person, cases in catalogue.people.items()}


def away(here: dict[PersonId, Cases[bool]], person: PersonId, picture: object, facts: Facts) -> bool:
    """Somebody away isn't in a picture of the town. `here` is `whereabouts`."""
    return picture in TOWN and not first(here[person], facts.holds)


def standing(here: dict[PersonId, Cases[bool]], facts: Facts, side: str, people: Sequence[Screen],
             spots: Sequence[Screen], poses: Sequence[Screen], work: Mapping[PersonId, str],
             own: Mapping[PersonId, Facts] = {}) -> dict[PersonId, Stand | Lost]:
    """Everybody whose record puts them somewhere, in the roster's order. Whether somebody who follows is away is asked once the
    picture they follow into is known. `own` is whose records are read by other facts than the rest (`by_facts.read_by`)."""
    theirs: dict[PersonId, list[Screen]] = {person: [] for person in here}
    for record in people:
        theirs[PersonId(record.id)].append(record)
    places = {spot.id: spot for spot in spots}
    instead, states = {name: spot.instead for name, spot in places.items()}, states_of(poses)
    out: dict[PersonId, Stand | Lost] = {}
    for person, records in theirs.items():
        got = stands(person, records, side, own.get(person, facts), places, instead, states, work.get(person))
        if got is None or (isinstance(got, Stand) and not got.beside
                           and away(here, person, places[got.spot].fields["picture"], facts)):
            continue
        out[person] = got
    return out


def up_at_work(by_night: dict[PersonId, Stand | Lost], person: PersonId, by_day: Callable[[], dict[PersonId, Stand | Lost]]) -> dict[PersonId, Stand | Lost]:
    """With somebody whose hands have work by night, and whom their record lays down, where they are by day."""
    lying = by_night.get(person)
    if not isinstance(lying, Stand) or lying.pose not in LIES:
        return by_night
    return {p: got for p, got in by_night.items() if p != person} | {p: got for p, got in by_day().items() if p == person}


def across(there: Mapping[PersonId, Stand], first_row: Screen, second_row: Screen) -> tuple[FigureView, ...]:
    """Two rows sitting face to face (ruling 614): the first half from the first place of the one, the rest along the other so
    that the last is across from the first. They take every other place where both rows have room for that. The row nearer to us
    has its back to us."""
    half, order = (len(there) + 1) // 2, [*there]
    rows = seats_of(first_row.fields), seats_of(second_row.fields)
    apart = 2 if all(2 * half - 1 <= len(row) for row in rows) else 1
    poses = ("sitting", "sitting_back") if rows[0][0][1] < rows[1][0][1] else ("sitting_back", "sitting")
    return tuple(FigureView(person, there[person].piece, pose, *row[n * apart])
                 for row, pose, people in zip(rows, poses, (order[:half], order[half:][::-1])) for n, person in enumerate(people))


def indoors(got: Stand, shut: Collection[str], side: str) -> bool:
    """In a finished house and out of sight: whoever sleeps there, and by night whoever lies there at all (1218)."""
    return got.spot in shut and (got.pose in SLEEPS or side == "night" and got.pose in LYING)


def seated(everyone: Mapping[PersonId, Stand | Lost], picture: str, scene: Collection[PersonId],
           spots: Sequence[Screen], after: Mapping[PersonId, Stand] | None = None, table: Sequence[FigureView] = (),
           beds: Mapping[str, tuple[int, int, int]] = {}, abed: Mapping[tuple[str, str], str] = {}, last: Collection[PersonId] = (), side: str = "",
           shut: Collection[str] = ()) -> Seated:
    """Whoever is in the scene is seated first, then those not at work there, then those at work, each in the order given. A
    seat is taken once, so a row counted from another's other end gets what that one has left. `after` take what is left, in
    their order. `table` have their places before anybody. The first to sleep at a spot with a bed (`beds_of`) lies on it, and
    keeps their seat from the rest. Whoever sleeps at a `shut` spot (`pieces.shut_of`) is inside, unless the scene has them (1113).
    `last` get what everybody else leaves, and no bed (1165)."""
    places = {spot.id: seats_of(spot.fields, side) for spot in spots if spot.fields["picture"] == picture}
    taken = {(f.x, f.y) for f in table}
    figures = [*table]
    unseated: list[tuple[PersonId, str]] = []
    crowded: dict[PersonId, Stand] = {}
    there = [(person, got) for person, got in everyone.items() if isinstance(got, Stand) and got.spot in places
             and (person in scene or not indoors(got, shut, side))]
    empty = dict(beds)
    for person, got in (*sorted(there, key=lambda one: (one[0] not in scene, one[0] in last, one[1].at_work)), *(after or {}).items()):
        bed = got.spot in empty and (got.piece, got.pose) in abed
        seat = None if bed and person in last else next((s for s in places[got.spot] if s not in taken), None)
        if seat is None:
            if got.at_work or person in (after or {}):
                crowded[person] = got
            else:
                unseated.append((person, got.spot))
            continue
        taken.add(seat)
        state, at = got.pose, seat
        if bed:
            x, y, past = empty.pop(got.spot)
            state, at = abed[got.piece, got.pose], (x, y)
            places[got.spot] = tuple((sx + past, sy) for sx, sy in places[got.spot] if (sx, sy) not in taken)
        figures.append(FigureView(person, got.piece, state, *at))
    return Seated(tuple(sorted(figures, key=lambda f: (f.y, f.x))), tuple(unseated), crowded)
