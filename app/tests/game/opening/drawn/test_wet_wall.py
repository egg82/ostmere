"""Ruling 574: wet wood darkens the wood of whichever wall stands. Asked of the compiled game's picture."""
from collections.abc import Mapping
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Facts, Value
from ashfall_app.design.ids import PlaceId, StateId
from ashfall_app.economy.state import Economy
from ashfall_app.game.drawn import Light, PieceView
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import FromEconomy, Seam
from ashfall_app.game.save import Save
from ashfall_app.game.town import picture
from tests.design.design_sheets import compiled
from tests.game.opening.drawn.test_still_drawn import at_start, put_so

FILM_OF = {("opened_drying", "bare"): "film", ("opened_drying", "drying"): "film_drying", ("short_drying_wall", "short"): "film_short"}


def wet_save(laid: int, running: bool, digs: str | None) -> Save:
    states: dict[str, bool | str] = {} if digs is None else {"mary_digs": digs}
    return put_so(at_start("i-2"), "FO1", stages={"lay_to_dry": laid}, states=states)


def seam(running: bool) -> Seam:
    """`lay_to_dry_running` is counted from the jobs in hand, so it is said here."""
    class Said(FromEconomy):
        def measured(self, facts: Facts) -> Mapping[StateId, Value]:
            return {**super().measured(facts), StateId("lay_to_dry_running"): running}

    def known(economy: Economy, catalogue: Catalogue) -> FromEconomy:
        return Said(economy, catalogue)
    return replace(Seam(), known=known)


def drawn(save: Save, running: bool, light: Light) -> tuple[PieceView, ...]:
    """The town's pieces, in the order they are drawn."""
    got = picture(compiled(), facts_of(save, compiled(), seam(running)), PlaceId("town"), light)
    assert got is not None
    return got.pieces


@pytest.mark.parametrize("light", [Light.DAY, Light.NIGHT])
@pytest.mark.parametrize("digs", [None, "stream", "stone"])
@pytest.mark.parametrize(("laid", "running"), [(0, False), (1, False), (0, True), (2, True)])
def test_the_film_is_of_the_one_wall_that_stands_and_lies_over_it(light: Light, digs: str | None, laid: int, running: bool) -> None:
    pieces = drawn(wet_save(laid, running, digs), running, light)
    walls = [p for p in pieces if p.piece in {piece for piece, _ in FILM_OF}]
    films = [p for p in pieces if p.piece == "wet_wood" and str(p.state).startswith("film")]
    assert len(walls) == (1 if digs == "stone" or laid or running else 0)
    assert [f.state for f in films] == [FILM_OF[w.piece, str(w.state)] for w in walls]
    for wall, film in zip(walls, films):
        assert (film.x, film.y, film.layer) == (wall.x, wall.y, wall.layer)
        assert pieces.index(film) > pieces.index(wall)
