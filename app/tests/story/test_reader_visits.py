"""The game picks the scenes that the sheets' own reader does, in the order the requirements give."""
from functools import cache

import pytest
import sheet_model

from ashfall_app.design.catalogue import Catalogue
from tests.design.design_sheets import SHEETS
from tests.story.reader_visits import Compared, compare

STRETCHES = tuple(sorted(p.parent.name for p in SHEETS.glob("*/stretch.json")))


@cache
def sheets() -> list[sheet_model.Sheet]:
    return sheet_model.load(SHEETS)


def play(made: Catalogue, stretch: str, player: int) -> list[Compared]:
    upto = next(n for n, s in enumerate(sheets(), 1) if s.id == stretch)
    return compare(made, sheets()[:upto], player)


@pytest.mark.parametrize("stretch", STRETCHES)
def test_the_reader_and_the_game_play_the_same_scenes(made: Catalogue, stretch: str) -> None:
    visits = play(made, stretch, 1)
    assert not [v for v in visits if "fault" in v.why()]
    assert len(visits) == 8 and any(v.game for v in visits)


@pytest.mark.parametrize(("why", "stretch", "player"), (("EN15", "ii-4", 0), ("319", "i-3", 7), ("EN12", "v-6", 1), ("EN19", "ii-2", 0)))
def test_each_known_difference_is_met(made: Catalogue, why: str, stretch: str, player: int) -> None:
    """So that a comparison with none of them can't pass for agreement."""
    assert why in {found for v in play(made, stretch, player) for found in v.why()}
