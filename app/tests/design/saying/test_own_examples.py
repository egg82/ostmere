"""EN73, rulings 496 to 503: a line with numbers comes to its own example, word for word as its sheet has it, and one whose number is
set by the design says it with no blank."""
from collections.abc import Mapping
from dataclasses import replace
from typing import Any

import pytest
from test_compile_sheets import raw
from tests.story import small as story

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.api import new_save
from ashfall_app.game.blanks import spoken
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.story.state import Since

DAYS = 30


def sheet(line: str) -> Mapping[str, Any]:
    [found] = [row for _, row in raw()["lines"] if row["id"] == line]
    return found


def example(line: str) -> str:
    row = sheet(line)
    assert row["fills"]
    return row["text"].format(**{name: fill["example"] for name, fill in row["fills"].items()})


def says(made: Catalogue, save: Save, line: str) -> str:
    return spoken(save, made, next(x for each in made.lines.values() for x in each if x.id == line), Seam())


def at(made: Catalogue, opened: int = 0, **stores: int) -> Save:
    """On the thirtieth day, with these in store and the first face opened so many days before."""
    save = story.with_states(new_save(made, 7, 20 * 3600), martin_is="town")
    held = {**save.economy.stores, **{StoreId(name): put(units(n), save.economy.time) for name, n in stores.items()}}
    save = replace(save, calendar=replace(save.calendar, days=DAYS), economy=replace(save.economy, stores=held))
    return replace(save, story=replace(save.story, since={**save.story.since, "first_face": Since(DAYS - opened, 0)}))


def test_r496_the_days_of_digging_are_those_since_the_first_face_was_opened(made: Catalogue) -> None:
    assert says(made, at(made, opened=9, ore=40), "nag.2210") == example("nag.2210")
    assert "It's six days since" in says(made, at(made, opened=6, ore=40), "nag.2210")


def test_r497_the_people_with_picks_are_those_a_face_holds(made: Catalogue) -> None:
    assert says(made, at(made), "o_tools.left") == example("o_tools.left")


def test_the_iron_nobody_asked_for_is_what_the_ore_and_charcoal_in_store_make(made: Catalogue) -> None:
    assert says(made, at(made, ore=80, charcoal=40), "o_iron.left") == example("o_iron.left")


@pytest.mark.parametrize("line", ["met_home.8", "screen.2303", "lamp_1.4", "lamp_3.2"])
def test_r499_to_r503_a_number_the_design_sets_is_in_the_lines_own_words(made: Catalogue, line: str) -> None:
    assert "fills" not in sheet(line)
    assert says(made, at(made), line) == sheet(line)["text"]
