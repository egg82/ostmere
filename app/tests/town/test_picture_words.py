"""Every picture the sheets draw has words for what it shows (ruling 523): the wire takes no empty ones."""
import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.game.drawn import Light
from ashfall_app.game.town import drawn
from tests.design.design_sheets import compiled
from tests.town.sheets import facts


@pytest.fixture(scope="module")
def made() -> Catalogue:
    """Timed apart from the check: the first to ask compiles the sheets."""
    return compiled()


def test_every_picture_of_the_sheets_has_words(made: Catalogue) -> None:
    names = [s.id for s in made.screens if s.kind == "pictures"]
    seen = {name: got for name in names if (got := drawn(made, facts(made), name, Light.DAY))}
    assert len(seen) > 20 and [name for name, got in seen.items() if not got.shows] == []
