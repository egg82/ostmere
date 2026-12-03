"""Week two's plays (routes.py) and what the verdicts read off them, built once per session in a fixture's setup (playthrough
tests, which their CI job's timeout budgets). Every chapter of routes.CHAPTERS gets the same fixtures, built from its name
and its row of checks/chapters.toml (`chapter_fixtures`), so a new chapter adds none here: `<chapter>_route` takes its
route by indirect parametrization, `<chapter>_counts` the typical route's per-visit counts (its heavy steps read first, a
part to a setup, `week_part`), `<chapter>_marks` its visits marked for the readout, `two_am_<chapter>_run` the 2 AM replay
pair, `<chapter>_cures` the cures gate over typical's play from the row's `cures_from` beat, and `rebased_<chapter>`, for
every chapter but the last, typical's saved end of the chapter loaded under the next one's rules. `chapter_play`,
`chapter_visits` and `edge_route` are the same plays for a test parametrized over chapters (by (chapter, route), by
chapter, and by route through the last chapter, the edge of written content); `week_days_part` a part of a chapter's
route's calendar days (counted ahead of the readouts, a part to a setup) and `two_am_part` a part of a long 2 AM replay;
`twelve_ladder` a route's ladder readout,
`fifteen_worth` and `fifteen_stints` typical's worth readouts, `rebased_inputs` a saved rebased save's stamped inputs
beside today's (ends.py). A test reading one is marked playthrough."""
import os
from collections import Counter
from collections.abc import Callable, Generator
from functools import cache

import pytest

from tests import memo
from tests.daythree.counters import counters
from tests.daytwo.checks import checks as checks2
from tests.daytwo.conftest import PLAY_TIMEOUT_S
from tests.daytwo.play.player import DayTwoPlayer
from tests.dayone.pacing.parity import Measured
from tests.weektwo import ends, keys, rebased, verdicts
from tests.weektwo.keying import snapshot
from tests.plays import mark_plays
from tools import weektwo_shards as shards
from tests.dayone.fights import cures
from tests.ladder import readout
from tests.worth import readout as worth
from tests.worth import stints
from tests.weektwo import routes
from tests.weektwo.checks import chapter_checks
from tests.weektwo.checks.chapter_checks import EDGE
from tests.weektwo.rebased import Rebased
from tests.weektwo.routes import CHAPTERS, from_saved, fifteen, twelve

Counted = tuple[DayTwoPlayer, list[counters.Counts]]


@cache
def counted(chapter: str) -> Counted:
    p = from_saved(chapter, "typical")
    return p, verdicts.counts(p, verdicts.CHAPTERS[chapter], verdicts.typical_decided(chapter))


@cache
def marked(chapter: str) -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks/checks.marks)."""
    return checks2.marks(from_saved(chapter, "typical"), first=1)


def chapter_fixtures(chapter: str) -> dict[str, Callable[..., object]]:
    """The fixtures every chapter has, by name, each built in setup."""
    def route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
        name: str = request.param
        return name, from_saved(chapter, name)

    def counts() -> Counted:
        return counted(chapter)

    def marks() -> dict[str, str]:
        return marked(chapter)

    def two_am() -> tuple[Measured, Measured]:
        return verdicts.two_am(0, chapter)

    def uncured() -> list[str]:
        p = from_saved(chapter, "typical")
        return cures.uncured(p, p.landed_at[str(chapter_checks.row(chapter)["cures_from"])])

    def rebased_end() -> Rebased:
        return rebased.from_saved(chapter)

    found: dict[str, Callable[..., object]] = {f"{chapter}_route": route, f"{chapter}_counts": counts,
                                               f"{chapter}_marks": marks, f"two_am_{chapter}_run": two_am}
    if "cures_from" in chapter_checks.row(chapter):
        found[f"{chapter}_cures"] = uncured
    if chapter in rebased.OLD:
        found[f"rebased_{chapter}"] = rebased_end
    return found


FIXTURES = {name: fn for c in CHAPTERS for name, fn in chapter_fixtures(c).items()}
for _name, _fn in FIXTURES.items():
    globals()[_name] = pytest.fixture(scope="session", name=_name)(_fn)

ROUTE_PLAYS = tuple(f"{c}_route" for c in CHAPTERS)
"""The route fixtures in the order their plays build on each other (each chapter's play is the one before it played on)."""
AFTER = {f"rebased_{c}": chapter_checks.rebased_in(c) for c in rebased.OLD}
"""The chapter whose play each saved-end fixture's test plays on."""
EIGHT_PLAYS = frozenset({*FIXTURES, "week_part", "week_days", "week_days_part", "two_am_part", "twelve_ladder",
                         "rebased_inputs", "fifteen_worth", "fifteen_stints", "chapter_play", "chapter_visits", "edge_route"})
"""Every fixture that reads a week-two play."""


def route_index(item: pytest.Item, name: str) -> int | None:
    """Where in the chapter order the route play fixture `name` of a test plays, or None for a fixture that is no route's."""
    params = getattr(getattr(item, "callspec", None), "params", {})
    if name in ROUTE_PLAYS:
        return ROUTE_PLAYS.index(name)
    if name == "chapter_play":
        return CHAPTERS.index(params[name][0])
    return len(CHAPTERS) - 1 if name == "edge_route" else None


def played_first(item: pytest.Item) -> tuple[int, int]:
    """Tests reading a route's play run first, chapter by chapter, then the counting's parts, so each play's and each
    part's setup is paid by a test of its own and not by whichever readout or cap-loss test happens to come first."""
    names = getattr(item, "fixturenames", ())
    uses = [i for name in names if (i := route_index(item, name)) is not None]
    return (0, min(uses)) if uses else (1, 0) if {"week_part", "week_days_part", "two_am_part"} & set(names) else (2, 0)


def play_of(item: pytest.Item) -> tuple[str, str] | None:
    """The (chapter, route) play a test reads, or None when it reads none of week two's plays. Each is played from the
    saved end of the chapter before, so one is independent of every other."""
    params = getattr(getattr(item, "callspec", None), "params", {})
    for name in getattr(item, "fixturenames", ()):
        chapter = next((c for c in CHAPTERS if c in name.split("_")), None)
        if name in ROUTE_PLAYS or name == "twelve_ladder":
            return name.split("_")[0], params[name]
        if name in ("week_days", "chapter_play"):
            return params[name]
        if name == "week_days_part":
            return params[name][:2]
        if name == "two_am_part":
            return params[name][0], "whenever"
        if name == "week_part":
            return params[name][0], "typical"
        if name in ("rebased_inputs", "chapter_visits"):
            return params[name], "typical"
        if name == "edge_route":
            return EDGE, params[name]
        if name in AFTER:
            return AFTER[name], "typical"
        if name.startswith("two_am_") and chapter:
            return chapter, "whenever"
        if chapter and name in EIGHT_PLAYS:
            return chapter, "typical"
    return None


def named_shard(item: pytest.Item) -> str | None:
    """The shard a test's `weektwo_shard` marker names, or None."""
    marker = item.get_closest_marker("weektwo_shard")
    return marker.args[0] if marker else None


def group_by_play(items: list[pytest.Item]) -> None:
    """Under `pytest -n N --dist loadgroup`, a play's readers share one worker, which builds it once; without xdist the
    marker does nothing."""
    for item in items:
        play = play_of(item)
        if play is not None:
            item.add_marker(pytest.mark.xdist_group("-".join(play)))
        elif EIGHT_PLAYS & set(getattr(item, "fixturenames", ())):
            raise pytest.UsageError(f"{item.nodeid} reads a week-two play that play_of does not place in a (chapter, route)")


@pytest.hookimpl(tryfirst=True)   # xdist reads the group markers in its own hook, which runs after a conftest's unless this does
def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    mark_plays(items, EIGHT_PLAYS, PLAY_TIMEOUT_S)
    group_by_play(items)
    keep_shard(config, items)
    keep_slice(config, items)
    items.sort(key=played_first)


def keep_shard(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Under WEEKTWO_SHARD, deselect the week-two tests another shard runs (tools/weektwo_shards.py); tests elsewhere
    are kept."""
    name = shards.chosen()
    if name is None:
        return
    dropped = [i for i in items if shards.in_week_two(i) and shards.shard_of(play_of(i), named_shard(i)) != name]
    if dropped:
        config.hook.pytest_deselected(items=dropped)
        gone = set(map(id, dropped))
        items[:] = [i for i in items if id(i) not in gone]


FULL_RUN_ONLY = frozenset({f"{c}_counts" for c in CHAPTERS} | {"week_part", "rebased_inputs", "chapter_visits"} | set(AFTER))
"""The fixtures that read what only the full run writes: a chapter's own saved end, its heavy-step readings and its
rebased save, all under keys a changed chapter does not have yet."""


def keep_slice(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Under WEEKTWO_SLICE, keep of the week-two tests the slice's (tools/weektwo_shards.py); tests elsewhere are kept."""
    chosen = shards.sliced()
    if chosen is None:
        return
    named = shards.files()

    def kept(item: pytest.Item) -> bool:
        if shards.SMOKE in chosen:
            return item.get_closest_marker(shards.SMOKE) is not None
        play = play_of(item)
        mine = (play is not None and play[0] in chosen) or item.path.resolve() in named
        return mine and not FULL_RUN_ONLY & set(getattr(item, "fixturenames", ()))

    dropped = [i for i in items if shards.in_week_two(i) and not kept(i)]
    if dropped:
        config.hook.pytest_deselected(items=dropped)
        gone = set(map(id, dropped))
        items[:] = [i for i in items if id(i) not in gone]


@pytest.hookimpl(wrapper=True)
def pytest_runtest_call(item: pytest.Item) -> Generator[None, None, None]:
    """A play first built while a test's body runs is one `play_of` never placed: it was paid in whichever shard the test
    fell into. Fixture setup, which runs before this, is where plays are built; a test marked `weektwo_shard` names its shard."""
    routes.hidden_play_in = None if named_shard(item) else item.nodeid
    try:
        return (yield)
    finally:
        routes.hidden_play_in = None


@pytest.fixture(scope="session", autouse=True)
def chapter_keys_hashed(tmp_path_factory: pytest.TempPathFactory) -> Generator[None, None, None]:
    """Every chapter's key hashed in a fixture of its own (it builds the rules through each chapter's last day, keys.shapes):
    the first test to read a key is not charged it, and only a fixture that is not a play is guarded apart from the test
    (tests/time_gate.py). What it hashes and loads is kept for the processes a test starts in a copy of the tree, which
    would hash the same files and build the same rules again (tests/weektwo/keying/snapshot.py)."""
    os.environ[memo.MEMO_ENV] = str(tmp_path_factory.mktemp("memo"))
    keys.clear()
    with snapshot.remembering():
        keys.key(keys.ORDER[-1])
        keys.checks()
    yield
    del os.environ[memo.MEMO_ENV]


@pytest.fixture(scope="session")
def chapter_play(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    """(route, its play through the chapter), for a test parametrized by (chapter, route)."""
    chapter, name = request.param
    return name, from_saved(chapter, name)


@pytest.fixture(scope="session")
def chapter_visits(request: pytest.FixtureRequest) -> tuple[Counted, dict[str, str]]:
    """(`<chapter>_counts`, `<chapter>_marks`), for a test parametrized by chapter."""
    chapter: str = request.param
    return counted(chapter), marked(chapter)


@pytest.fixture(scope="session")
def edge_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    """(route, its play through the last chapter, the edge of written content)."""
    name: str = request.param
    return name, from_saved(EDGE, name)


@pytest.fixture(scope="session")
def week_part(request: pytest.FixtureRequest) -> tuple[int, verdicts.Decided]:
    """(the part, what its heavy steps decide)."""
    chapter, part = request.param
    return part, verdicts.decided_in(chapter, part)


@pytest.fixture(scope="session")
def week_days(request: pytest.FixtureRequest) -> tuple[DayTwoPlayer, list[Counter[str]]]:
    """One chapter's route's arrivals by kind per whole calendar day after week one's, through the chapter
    (verdicts.chapter_days), counted in setup."""
    chapter, route = request.param
    p = verdicts.PLAYS[chapter](route)
    return p, verdicts.chapter_days(chapter, route, p)


@pytest.fixture(scope="session")
def week_days_part(request: pytest.FixtureRequest) -> int:
    """How many days part k of one chapter's route's calendar days holds (verdicts.calendar_part), counted in setup
    before the readouts that read them."""
    chapter, route, k = request.param
    return len(verdicts.calendar_part(verdicts.PLAYS[chapter](route), k))


@pytest.fixture(scope="session")
def two_am_part(request: pytest.FixtureRequest) -> tuple[Measured, Measured]:
    """Part k of a chapter's 2 AM replay pair (verdicts.two_am_part), played in setup before the babysitter's check."""
    chapter, k = request.param
    return verdicts.two_am_part(chapter, k)


@pytest.fixture(scope="session")
def twelve_ladder(request: pytest.FixtureRequest) -> tuple[str, str]:
    """(route, its ladder readout: tests/ladder/readout.py), read in setup."""
    name: str = request.param
    return name, readout.route_text(name, twelve(name))


@pytest.fixture(scope="session")
def rebased_inputs(request: pytest.FixtureRequest) -> tuple[str, str]:
    """A chapter's saved rebased save's stamped inputs, and today's: typical's play to the chapter's end, from its
    checkpoint (rebased.todays_inputs)."""
    chapter: str = request.param
    p = verdicts.PLAYS[chapter]("typical")
    now = rebased.todays_inputs(chapter, p)
    return (ends.rebased_text(chapter).inputs if ends.available(chapter) else now), now


@pytest.fixture(scope="session")
def fifteen_worth() -> str:
    """Typical's worth readout through day fifteen (tests/worth/readout.py), read in setup."""
    return worth.text(fifteen(worth.ROUTE))


@pytest.fixture(scope="session")
def fifteen_stints() -> str:
    """The worth readout's route with its own rules (tests/worth/stints.py), read in setup."""
    return stints.text(fifteen(worth.ROUTE), worth.ROUTE)
