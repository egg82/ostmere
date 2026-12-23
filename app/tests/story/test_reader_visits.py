"""The game picks the scenes that the sheets' own reader does, in the order the requirements give."""
from functools import cache

import pytest
import sheet_model

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.game.calendar import LONG_AWAY
from tests.design.design_sheets import SHEETS
from tests.story.reader_visits import VISITS, Compared, compare

@cache
def sheets() -> list[sheet_model.Sheet]:
    return sheet_model.played(sheet_model.load(SHEETS))


STRETCHES = tuple(sorted(s.id for s in sheets()))
"""Those that the reader plays: all from the one it begins in."""


def play(made: Catalogue, stretch: str, player: int) -> list[Compared]:
    upto = next(n for n, s in enumerate(sheets(), 1) if s.id == stretch)
    return compare(made, sheets()[:upto], player)


@pytest.mark.parametrize("stretch", STRETCHES)
def test_the_reader_and_the_game_play_the_same_scenes(made: Catalogue, stretch: str) -> None:
    visits = play(made, stretch, 1)
    assert not [v for v in visits if "fault" in v.why()]
    assert len(visits) == len(VISITS) and any(v.game for v in visits)
    assert all(v.away >= LONG_AWAY or not v.home for v in visits)


@pytest.mark.parametrize(("act", "versions"), ((1, 2), (2, 2), (3, 2), (4, 2), (5, 1)))
def test_en25_the_days_away_pick_what_is_said_on_coming_home_in_the_first_stretch_of_an_act(made: Catalogue, act: int, versions: int) -> None:
    """After 3, 14 and 60 days away, at least so many different ones. Act 5's first stretch has none that turns on the days."""
    first = next(s.id for s in made.stretches if s.act == act and s.id in STRETCHES)
    openers = [v.home[0] for v in play(made, first, 1) if v.home]
    assert len(openers) == 3 and len(set(openers)) >= versions


@pytest.mark.parametrize(("why", "stretch", "player"), (("EN15", "ii-4", 1), ("EN12", "v-6", 1), ("EN19", "ii-2", 0),
                                                       ("352", "v-5", 0)))
def test_each_known_difference_is_met(made: Catalogue, why: str, stretch: str, player: int) -> None:
    """So that a comparison with none of them can't pass for agreement."""
    assert why in {found for v in play(made, stretch, player) for found in v.why()}
