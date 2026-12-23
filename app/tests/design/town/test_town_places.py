"""SC59 over the real sheets: by day and by night, everybody in a picture has a spot, a pose and a seat."""
from functools import cache

import pytest
import sheet_model
from tests.design.design_sheets import SHEETS

from ashfall_app.design.catalogue import Catalogue
from tests.design.town.faults import Fault, Town
from tests.design.town.players import visits

ACTS = ("i", "ii", "iii", "iv", "v", "after the acts")

SEATS = "Does the spot hold one more, or does this person stand somewhere else? (asked with #1037)"
KNOWN: dict[Fault, tuple[tuple[str, ...], str]] = {
    ("full", "elizabeth", "beds"): (("i",), SEATS),
    ("full", "joan", "beds"): (("i",), SEATS),
    ("full", "martin", "by_fire"): (("i",), SEATS),
    ("full", "richard", "by_fire"): (("i",), SEATS),
    ("full", "martin", "field"): (("i",), SEATS),
    ("full", "richard", "field"): (("i",), SEATS),
    ("full", "richard", "fire_far"): (("i",), SEATS),
    ("full", "mary", "fire_left_front"): (("i",), SEATS),
    ("full", "edward", "fire_right_front"): (("i", "ii", "iii", "iv", "v"), SEATS),
    ("full", "richard", "hearth_right"): (("i",), SEATS),
    ("full", "ivo", "woodstack"): (("i", "ii", "iii"), SEATS),
    ("full", "john", "woodstack"): (("i",), SEATS),
    ("full", "davy", "post_store"): (("iii",), SEATS),
    ("full", "humphrey", "post_store"): (("iii",), SEATS),
    ("full", "lettice", "post_store"): (("iii", "iv", "v", "after the acts"), SEATS),
    ("full", "hugh", "woodstack"): (("iii",), SEATS),
    ("full", "lewis", "forge"): (("iv", "v"), SEATS),
    ("full", "helen", "stream"): (("iv", "v"), SEATS),
    ("full", "maud", "stream"): (("iv", "v"), SEATS),
}
"""The sheets' own faults: the acts whose players meet each, and what was asked of the design. A row goes as soon as they
don't meet it."""


@cache
def sheets() -> list[sheet_model.Sheet]:
    return sheet_model.closed(sheet_model.load(SHEETS))


def act_of(stretch: str) -> str:
    head = stretch.split("-")[0]
    return head if head in ACTS else ACTS[-1]


@pytest.mark.parametrize("act", ACTS)
def test_nobody_is_without_a_seat_a_spot_or_a_pose(made: Catalogue, act: str) -> None:
    town, found, players = Town(made), set[Fault](), 0
    for n, sheet in enumerate(sheets(), 1):
        if act_of(sheet.id) != act:
            continue
        for facts in visits(made, sheets()[:n]):
            found |= town.faults(facts)
            players += 1
    assert players
    assert found == {f for f, (acts, _) in KNOWN.items() if act in acts}
