"""SC59 over the real sheets: by day and by night, everybody in a picture has a spot, a pose and a seat."""
from functools import cache

import pytest
import sheet_model
from tests.design.design_sheets import loaded

from ashfall_app.design.catalogue import Catalogue
from tests.design.town.faults import Fault, Town
from tests.design.town.players import visits

KNOWN: dict[Fault, tuple[tuple[str, ...], str]] = {}
"""The sheets' own faults: the stretches whose players meet each, and what was asked of the design. A row goes as soon as they
don't meet it."""


@cache
def sheets() -> list[sheet_model.Sheet]:
    return sheet_model.closed(sheet_model.played([*loaded()]))


STRETCHES = tuple(s.id for s in sheets())


@pytest.mark.parametrize("stretch", STRETCHES)
def test_nobody_is_without_a_seat_a_spot_or_a_pose(made: Catalogue, stretch: str) -> None:
    town, found, players = Town(made), set[Fault](), 0
    for facts in visits(made, sheets()[:STRETCHES.index(stretch) + 1]):
        found |= town.faults(facts)
        players += 1
    assert players
    assert found == {f for f, (stretches, _) in KNOWN.items() if stretch in stretches}
