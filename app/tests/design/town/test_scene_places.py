"""SC12 and SC13 over every beat of the sheets: its backdrop is a picture with a size, or it is told nowhere, and each of its
`who` has a record that can put them in that picture, or a record with a pose and `seats` or somebody in the town to stand next
to (ruling 565). That reads no condition, so it is the most that can ever be drawn."""
import json
import re

from tests.design.design_sheets import SHEETS

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.effects import CardTarget
from ashfall_app.design.ids import PLAYER, PersonId
from ashfall_app.design.records import Beat, Company, PersonTarget, PieceTarget, Screen
from ashfall_app.design.sides import parts, told, words
from ashfall_app.engine.core.ids import CardId


def nowhere() -> set[str]:
    """`where` isn't compiled, so it is read off the sheets."""
    rows = (json.loads(line) for path in SHEETS.glob("*/beats.jsonl") for line in path.read_text().splitlines() if line.strip())
    return {row["id"] for row in rows if row.get("where") == "nowhere"}


class Reach:
    """The pictures each person or piece has a spot in, under some condition."""

    def __init__(self, made: Catalogue) -> None:
        of = {kind: [s for s in made.screens if s.kind == kind] for kind in ("people", "spots", "scene")}
        self.people, self.spots = of["people"], {s.id: s for s in of["spots"]}
        self.pieces: dict[str, list[Screen]] = {}
        for record in of["scene"]:
            self.pieces.setdefault(record.id, []).append(record)
        self.cards = made.cards
        self.card_spots = {case.value for card in made.cards.values() for case in card.spot}

    def of_spot(self, spot: str) -> set[object]:
        record = self.spots.get(spot)
        if record is None:
            return set()
        return {record.fields["picture"]}.union(*(self.of_spot(to.value) for to in record.instead))

    def person(self, who: str, seen: frozenset[str] = frozenset()) -> set[object]:
        out = set[object]()
        for record in (r for r in self.people if r.id == who and who not in seen):
            for side in ("day", "night"):
                below, own = told(record, side, "spot")
                for spot in () if below else (case.value for case in own if isinstance(case.value, str)):
                    if spot == "follows":
                        out |= self.target(record.goes_with[side], seen | {who})
                    elif spot == "work":
                        for each in (*self.card_spots, *([record.idle[side]] if side in record.idle else [])):
                            out |= self.of_spot(each)
                    else:
                        out |= self.of_spot(spot)
        return out

    def target(self, target: Company, seen: frozenset[str]) -> set[object]:
        if isinstance(target, PersonTarget):
            return self.person(target.person, seen)
        if isinstance(target, CardTarget):
            return set[object]().union(*(self.of_spot(c.value) for c in self.cards[CardId(target.card)].spot))
        assert isinstance(target, PieceTarget)
        out = set[object]()
        for record in (r for r in self.pieces.get(target.piece, ()) if target.piece not in seen):
            for spot in (case.value for case in words(record.fields["spot"])):
                if spot == "follows":
                    out |= self.target(record.goes_with[""], seen | {target.piece})
                else:
                    out |= self.of_spot(spot)
        return out


def sized(made: Catalogue) -> set[str]:
    """Those `size` gives pixels for, as the drawing reads it."""
    return {str(s.id) for s in made.screens if s.kind == "pictures" and re.match(r"\d+ x \d+", str(s.fields["size"]))}


def test_every_beat_has_its_picture_and_everybody_a_place_in_it(made: Catalogue) -> None:
    away = nowhere()
    assert made.beats and away
    reach, pictures = Reach(made), sized(made)
    of = {who: reach.person(who) for who in {p for b in made.beats.values() for p in b.who}}
    posed = {r.id for r in reach.people if any(parts(r.fields.get(side)) for side in ("day", "night"))}
    seats = {s.id for s in made.screens if s.kind == "pictures" and s.fields.get("seats")}

    def stands(b: Beat, picture: str, who: str) -> bool:
        """A spot of their own, or ruling 565's: the seats, or in the town next to somebody who has a spot."""
        if picture in of[PersonId(who)]:
            return True
        room = b.seats or picture in seats or (picture == "town" and any("town" in of.get(p, ()) for p in (PLAYER, *b.who)))
        return who in posed and bool(room)
    told = [(b, case.value) for b in made.beats.values() for case in b.backdrop]
    found = [(str(b.id), "picture") for b, picture in told if picture not in pictures and b.id not in away]
    found += [(str(b.id), str(who)) for b, picture in told if picture in pictures for who in b.who if not stands(b, picture, who)]
    assert found == []
