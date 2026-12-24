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
