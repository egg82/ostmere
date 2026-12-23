"""Every picture the sheets draw has words for what it shows (ruling 523): the wire takes no empty ones."""
from ashfall_app.game.drawn import Light
from ashfall_app.game.town import drawn
from tests.design.design_sheets import compiled
from tests.town.sheets import facts


def test_every_picture_of_the_sheets_has_words() -> None:
    made = compiled()
    names = [s.id for s in made.screens if s.kind == "pictures"]
    seen = {name: got for name in names if (got := drawn(made, facts(made), name, Light.DAY))}
    assert len(seen) > 20 and [name for name, got in seen.items() if not got.shows] == []
