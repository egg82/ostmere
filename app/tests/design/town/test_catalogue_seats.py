"""Ruling 565: `seats`, a beat's or a picture's, names a row of that picture, and a backdrop with none is refused, but for the
town."""
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.checks import problems, stood
from ashfall_app.design.records import Screen


def changed(made: Catalogue, picture: str, seats: str | None) -> Catalogue:
    def one(s: Screen) -> Screen:
        return replace(s, fields={**s.fields, "seats": seats}) if (s.kind, s.id) == ("pictures", picture) else s
    return replace(made, screens=tuple(one(s) for s in made.screens))


def test_the_sheets_have_no_fault(made: Catalogue) -> None:
    assert list(stood(made)) == []


def test_a_pictures_seats_are_a_row_of_it_and_a_backdrop_has_one(made: Catalogue) -> None:
    beat = next(b for b in made.beats.values() if b.backdrop not in ("town", "nowhere") and b.seats is None)
    other = next(s.id for s in made.screens if s.kind == "spots" and s.fields["picture"] not in (beat.backdrop, None))
    assert f"{beat.backdrop}: seats {other}, which is no row of it" in list(stood(changed(made, beat.backdrop, other)))
    assert f"{beat.id}: its backdrop {beat.backdrop} has no seats" in list(stood(changed(made, beat.backdrop, None)))


def test_a_beats_own_seats_are_a_row_of_its_backdrop(made: Catalogue) -> None:
    ident, beat = next((i, b) for i, b in made.beats.items() if b.backdrop != "town")
    wrong = replace(made, beats={**made.beats, ident: replace(beat, seats="no_such_row")})
    assert list(stood(wrong)) == [f"{ident}: seats no_such_row, which is no row of {beat.backdrop}"]
    assert f"{ident}: seats no_such_row, which is no row of {beat.backdrop}" in problems(wrong, {})


def test_a_list_of_seats_is_two_rows_of_the_backdrop_with_room_for_the_who(made: Catalogue) -> None:
    holds = {(s.fields["picture"], s.id): int(str(s.fields["holds"])) for s in made.screens if s.kind == "spots"}
    ident, beat = next((i, b) for i, b in made.beats.items() if b.backdrop == "hall" and len(b.who) > 1)
    mine = [name for (picture, name), n in holds.items() if picture == beat.backdrop and n >= len(beat.who)]
    other = next(name for picture, name in holds if picture not in (beat.backdrop, None))
    small = next(name for (picture, name), n in holds.items() if picture == beat.backdrop and n < (len(beat.who) + 1) // 2)

    def said(*rows: str) -> list[str]:
        return list(stood(replace(made, beats={**made.beats, ident: replace(beat, seats=rows)})))
    assert said(mine[0], mine[1]) == []
    assert said(mine[0], other) == [f"{ident}: seats {other}, which is no row of {beat.backdrop}"]
    assert said(mine[0]) == said(mine[0], mine[0]) == said(*mine[:3]) == [f"{ident}: a list of seats is two rows"]
    assert said(mine[0], small) == [f"{ident}: seats {small}, which has no room for half of its who"]


def test_everybody_a_list_seats_has_a_drawing_that_sits(made: Catalogue) -> None:
    sits = {s.id for s in made.screens if s.kind == "files" and s.fields["state"] == "sitting"}
    pieces = {(s.id, str(s.fields.get("piece") or s.id)) for s in made.screens if s.kind == "people"}
    who = {p for b in made.beats.values() if isinstance(b.seats, tuple) for p in b.who}
    assert sits and {(p, piece) for p, piece in pieces if p in who and piece not in sits} == set()
