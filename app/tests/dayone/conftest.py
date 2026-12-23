"""Day one's shared plays (routes.py) as session fixtures, played once in a fixture's setup: `day_route` takes its
(route, seed) by indirect parametrization, as do `day_verdicts` and `day_uncured` (its checks, computed in setup). A
test reading one is marked playthrough (its CI job); a play is seconds long, so every test reading one runs under
PLAY_TIMEOUT_S (tests/plays.py), which a fixture's setup counts against."""
import pytest

from tests.dayone.fights import cures
from tests.dayone.player.player import DayOnePlayer
from tests.dayone.player.routes import day
from tests.dayone.checks.verdicts import verdicts
from tests.plays import mark_plays

DAY_PLAYS = frozenset({"day_route", "day_verdicts", "day_uncured"})
PLAY_TIMEOUT_S = 120


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    mark_plays(items, DAY_PLAYS, PLAY_TIMEOUT_S)


@pytest.fixture(scope="session")
def day_route(request: pytest.FixtureRequest) -> DayOnePlayer:
    name, seed = request.param
    return day(name, seed)


@pytest.fixture(scope="session")
def day_verdicts(request: pytest.FixtureRequest) -> tuple[str, int, dict[str, list[str]]]:
    """(route, seed, every check's problems), computed once in setup."""
    name, seed = request.param
    return name, seed, verdicts(name, seed)


@pytest.fixture(scope="session")
def day_uncured(request: pytest.FixtureRequest) -> list[str]:
    """(route, seed)'s chips shown with no cure on offer (cures.py), computed once in setup."""
    name, seed = request.param
    return cures.uncured(day(name, seed))
