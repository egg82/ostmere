"""The shared plays (routes.py) as session fixtures, so each is played once, in a fixture's setup rather than a test's
time. `a_route` takes its (route, seed) by indirect parametrization: `@pytest.mark.parametrize("a_route", plays(),
indirect=True)`; `an_after_end` likewise with after_end_plays()."""
import pytest

from tests.rules.play.afterend import AfterEnd, AfterEndPlayer
from tests.rules.play.playthrough import opening_rules
from tests.rules.play.routes import PUSH_ROUTES, EagerForager, after_end, eager, route
from tests.plays import mark_plays

PLAYS = frozenset({"typical", "by_hand", "fireback_first", "eager_forager", "a_route", "an_after_end"})
"""The fixtures that hand a test a whole play: a test using one must carry the playthrough marker (its CI job)."""


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    mark_plays(items, PLAYS, None)


@pytest.fixture(scope="session", autouse=True)
def the_opening_loaded() -> None:
    """The content every play reads, loaded in a fixture of its own: the first playthrough to run pays the load, and
    only a fixture that is not a play is guarded apart from the test (tests/time_gate.py)."""
    opening_rules()


@pytest.fixture(scope="session")
def the_push_routes_played() -> None:
    """The push routes played in a fixture that is not a play, so the first test to read one is not charged the build
    (tests/time_gate.py guards a play's setup as the test's own, under pytest.ini's hang guard)."""
    for name in PUSH_ROUTES:
        route(name)


@pytest.fixture(scope="session")
def typical(the_push_routes_played: None) -> AfterEndPlayer:
    return route("typical")


@pytest.fixture(scope="session")
def by_hand(the_push_routes_played: None) -> AfterEndPlayer:
    return route("by_hand")


@pytest.fixture(scope="session")
def fireback_first(the_push_routes_played: None) -> AfterEndPlayer:
    return route("fireback_first")


@pytest.fixture(scope="session")
def eager_forager() -> EagerForager:
    return eager()


@pytest.fixture(scope="session")
def a_route(request: pytest.FixtureRequest) -> AfterEndPlayer:
    name, seed = request.param
    return route(name, seed)


@pytest.fixture(scope="session")
def an_after_end(request: pytest.FixtureRequest) -> tuple[AfterEnd, AfterEndPlayer]:
    name, seed = request.param
    return after_end(name, seed)
