"""Week two's plays (routes.py) and what the verdicts read off them, built once per session in a fixture's setup (playthrough
tests, which their CI job's timeout budgets): `eight_route` takes its route by indirect parametrization, `eight_counts` the typical
route's per-visit counts (its heavy steps read first, a part to a setup, `week_part`), `week_days_part` a part of a route's calendar days (counted ahead of the readouts, a part to a setup), `two_am_part` a part of a long 2 AM replay, `eight_marks` its visits marked for the readout, `two_am_eight_run` the 2 AM replay pair;
the `nine_`, `eleven_`, `twelve_`, `fifteen_`, `sixteen_`, `eighteen_`, `nineteen_`, `twentytwo_`, `twentythree_` and
`twentyfive_`, `twentyseven_`, `twentynine_`, `thirty_`, `thirtyone_`, `thirtythree_`, `thirtysix_`, `thirtyseven_`, `thirtyeight_`, `thirtynine_`, `fortythree_`, `fortyfour_`, `fortyfive_`, `fortysix_`, `fifty_`, `fiftyone_`, `fiftytwo_` and `fiftythree_` fixtures the same for days nine, eleven, twelve, fifteen, sixteen, eighteen, nineteen, twenty-two, twenty-three, twenty-five, twenty-seven, twenty-nine, thirty, thirty-one, thirty-three, thirty-six, thirty-seven, thirty-eight, thirty-nine, forty-three, forty-four, forty-five, forty-six, fifty, fifty-one, fifty-two and fifty-three, `twelve_cures`, `fifteen_cures`, `sixteen_cures`, `eighteen_cures`, `nineteen_cures`, `twentytwo_cures`, `twentythree_cures`, `twentyfive_cures`, `twentyseven_cures`, `twentynine_cures`, `thirty_cures`, `thirtyone_cures`, `thirtythree_cures`, `thirtysix_cures`, `thirtyseven_cures`, `thirtyeight_cures`, `thirtynine_cures`, `fortythree_cures`, `fortyfour_cures`, `fortyfive_cures`, `fortysix_cures`, `fifty_cures`, `fiftyone_cures`, `fiftytwo_cures` and `fiftythree_cures` the cures gate over typical's days twelve to fifty-three, `twelve_ladder` a route's ladder readout, `fifteen_worth` and `fifteen_stints` typical's worth readouts, and `rebased_eight`, `rebased_nine`, `rebased_eleven`, `rebased_twelve`, `rebased_fifteen`, `rebased_sixteen`, `rebased_eighteen`, `rebased_nineteen`, `rebased_twentytwo`, `rebased_twentythree`, `rebased_twentyfive`, `rebased_twentyseven`, `rebased_twentynine`, `rebased_thirty`, `rebased_thirtyone`, `rebased_thirtythree`, `rebased_thirtysix`, `rebased_thirtyseven`, `rebased_thirtyeight`, `rebased_thirtynine`, `rebased_fortythree`, `rebased_fortyfour`, `rebased_fortyfive`, `rebased_fortysix`, `rebased_fifty`, `rebased_fiftyone` and `rebased_fiftytwo` typical's
saved day-eight end loaded under day nine, its day-nine end under day eleven, its day-eleven end under day twelve, its
day-twelve end under day fifteen, its day-fifteen end under day sixteen, its day-sixteen end under day eighteen, its
day-eighteen end under day nineteen, its day-nineteen end under day twenty-two, its day-twenty-two end under day
twenty-three, its day-twenty-three end under day twenty-five, its day-twenty-five end under day twenty-seven, its
day-twenty-seven end under day twenty-nine, its day-twenty-nine end under day thirty, its day-thirty end under
day thirty-one, its day-thirty-one end under day thirty-three, its day-thirty-three end under day thirty-six, its
day-thirty-six end under day thirty-seven, its day-thirty-seven end under day thirty-eight, its
day-thirty-eight end under day thirty-nine, its day-thirty-nine end under day forty-three, its
day-forty-three end under day forty-four, its day-forty-four end under day forty-five, its
day-forty-five end under day forty-six, its day-forty-six end under day fifty, its
day-fifty end under day fifty-one, its day-fifty-one end under day fifty-two and its day-fifty-two end under
day fifty-three;
`rebased_inputs` a saved rebased save's stamped inputs beside today's (ends.py). A test reading
one is marked playthrough."""
from collections import Counter
from collections.abc import Generator

import pytest

from tests.daythree.counters import counters
from tests.daytwo.checks import checks as checks2
from tests.daytwo.conftest import PLAY_TIMEOUT_S
from tests.daytwo.play.player import DayTwoPlayer
from tests.dayone.pacing.parity import Measured
from tests.weektwo import ends, rebased, verdicts
from tests.plays import mark_plays
from tools import weektwo_shards as shards
from tests.dayone.fights import cures
from tests.ladder import readout
from tests.worth import readout as worth
from tests.worth import stints
from tests.weektwo import routes
from tests.weektwo.rebased import Rebased
from tests.weektwo.routes import (
    CHAPTERS, eighteen, eleven, fifteen, nine, nineteen, sixteen, thirty, thirtyone, thirtyeight, thirtynine, fortythree, fortyfour, fortyfive, fortysix, fifty, fiftyone, fiftytwo, fiftythree, thirtyseven, thirtysix, thirtythree, twelve, twentyfive, twentynine, twentyseven, twentythree, twentytwo, week2,
)

EIGHT_PLAYS = frozenset({"eight_route", "eight_counts", "week_part", "two_am_eight_run", "nine_route", "nine_counts",
                         "nine_marks", "eight_marks", "two_am_nine_run", "week_days", "week_days_part", "two_am_part", "rebased_eight", "eleven_route",
                         "eleven_counts", "two_am_eleven_run", "rebased_nine", "twelve_route",
                         "twelve_counts", "two_am_twelve_run", "rebased_eleven", "rebased_twelve",
                         "twelve_cures", "twelve_ladder", "eleven_marks", "twelve_marks", "rebased_inputs",
                         "fifteen_route", "fifteen_counts", "two_am_fifteen_run", "fifteen_cures",
                         "fifteen_marks", "fifteen_worth", "fifteen_stints", "sixteen_route", "sixteen_counts", "two_am_sixteen_run",
                         "sixteen_cures", "sixteen_marks", "rebased_fifteen", "eighteen_route", "eighteen_counts",
                         "two_am_eighteen_run", "eighteen_cures", "eighteen_marks", "rebased_sixteen", "nineteen_route",
                         "nineteen_counts", "two_am_nineteen_run", "nineteen_cures", "nineteen_marks", "rebased_eighteen",
                         "twentytwo_route", "twentytwo_counts", "two_am_twentytwo_run", "twentytwo_cures",
                         "twentytwo_marks", "rebased_nineteen", "twentythree_route", "twentythree_counts",
                         "two_am_twentythree_run", "twentythree_cures", "twentythree_marks", "rebased_twentytwo",
                         "twentyfive_route", "twentyfive_counts", "two_am_twentyfive_run", "twentyfive_cures",
                         "twentyfive_marks", "rebased_twentythree", "twentyseven_route", "twentyseven_counts",
                         "two_am_twentyseven_run", "twentyseven_cures", "twentyseven_marks", "rebased_twentyfive",
                         "twentynine_route", "twentynine_counts", "two_am_twentynine_run", "twentynine_cures",
                         "twentynine_marks", "rebased_twentyseven",
                         "thirty_route", "thirty_counts", "two_am_thirty_run", "thirty_cures", "thirty_marks",
                         "rebased_twentynine",
                         "thirtyone_route", "thirtyone_counts", "two_am_thirtyone_run", "thirtyone_cures", "thirtyone_marks",
                         "rebased_thirty",
                         "thirtythree_route", "thirtythree_counts", "two_am_thirtythree_run", "thirtythree_cures",
                         "thirtythree_marks", "rebased_thirtyone",
                         "thirtysix_route", "thirtysix_counts", "two_am_thirtysix_run", "thirtysix_cures",
                         "thirtysix_marks", "rebased_thirtythree",
                         "thirtyseven_route", "thirtyseven_counts", "two_am_thirtyseven_run", "thirtyseven_cures",
                         "thirtyseven_marks", "rebased_thirtysix",
                         "thirtyeight_route", "thirtyeight_counts", "two_am_thirtyeight_run", "thirtyeight_cures",
                         "thirtyeight_marks", "rebased_thirtyseven",
                         "thirtynine_route", "thirtynine_counts", "two_am_thirtynine_run", "thirtynine_cures",
                         "thirtynine_marks", "rebased_thirtyeight",
                         "fortythree_route", "fortythree_counts", "two_am_fortythree_run", "fortythree_cures",
                         "fortythree_marks", "rebased_thirtynine",
                         "fortyfour_route", "fortyfour_counts", "two_am_fortyfour_run", "fortyfour_cures",
                         "fortyfour_marks", "rebased_fortythree",
                         "fortyfive_route", "fortyfive_counts", "two_am_fortyfive_run", "fortyfive_cures",
                         "fortyfive_marks", "rebased_fortyfour",
                         "fortysix_route", "fortysix_counts", "two_am_fortysix_run", "fortysix_cures",
                         "fortysix_marks", "rebased_fortyfive",
                         "fifty_route", "fifty_counts", "two_am_fifty_run", "fifty_cures",
                         "fifty_marks", "rebased_fortysix",
                         "fiftyone_route", "fiftyone_counts", "two_am_fiftyone_run", "fiftyone_cures",
                         "fiftyone_marks", "rebased_fifty",
                         "fiftytwo_route", "fiftytwo_counts", "two_am_fiftytwo_run", "fiftytwo_cures",
                         "fiftytwo_marks", "rebased_fiftyone",
                         "fiftythree_route", "fiftythree_counts", "two_am_fiftythree_run", "fiftythree_cures",
                         "fiftythree_marks", "rebased_fiftytwo"})


ROUTE_PLAYS = ("eight_route", "nine_route", "eleven_route", "twelve_route", "fifteen_route", "sixteen_route",
               "eighteen_route", "nineteen_route", "twentytwo_route",
               "twentythree_route", "twentyfive_route", "twentyseven_route", "twentynine_route", "thirty_route",
               "thirtyone_route", "thirtythree_route", "thirtysix_route",
               "thirtyseven_route", "thirtyeight_route", "thirtynine_route",
               "fortythree_route", "fortyfour_route", "fortyfive_route", "fortysix_route", "fifty_route",
               "fiftyone_route", "fiftytwo_route", "fiftythree_route")
"""The route fixtures in the order their plays build on each other (each chapter's play is the one before it played on)."""


def played_first(item: pytest.Item) -> tuple[int, int]:
    """Tests reading a route's play run first, chapter by chapter, then the counting's parts, so each play's and each
    part's setup is paid by a test of its own and not by whichever readout or cap-loss test happens to come first."""
    names = getattr(item, "fixturenames", ())
    uses = [i for i, fixture in enumerate(ROUTE_PLAYS) if fixture in names]
    return (0, min(uses)) if uses else (1, 0) if {"week_part", "week_days_part", "two_am_part"} & set(names) else (2, 0)


AFTER = {"rebased_eight": "nine", "rebased_nine": "eleven", "rebased_eleven": "twelve", "rebased_twelve": "twelve",
         "rebased_fifteen": "sixteen", "rebased_sixteen": "eighteen",
         "rebased_eighteen": "nineteen", "rebased_nineteen": "twentytwo",
         "rebased_twentytwo": "twentythree", "rebased_twentythree": "twentyfive",
         "rebased_twentyfive": "twentyseven", "rebased_twentyseven": "twentynine",
         "rebased_twentynine": "thirty", "rebased_thirty": "thirtyone",
         "rebased_thirtyone": "thirtythree", "rebased_thirtythree": "thirtysix",
         "rebased_thirtysix": "thirtyseven",
         "rebased_thirtyseven": "thirtyeight",
         "rebased_thirtyeight": "thirtynine",
         "rebased_thirtynine": "fortythree",
         "rebased_fortythree": "fortyfour",
         "rebased_fortyfour": "fortyfive",
         "rebased_fortyfive": "fortysix",
         "rebased_fortysix": "fifty",
         "rebased_fifty": "fiftyone",
         "rebased_fiftyone": "fiftytwo",
         "rebased_fiftytwo": "fiftythree"}
"""The chapter whose play each saved-end fixture's test plays on."""


def play_of(item: pytest.Item) -> tuple[str, str] | None:
    """The (chapter, route) play a test reads, or None when it reads none of week two's plays. Each is played from the
    saved end of the chapter before, so one is independent of every other."""
    params = getattr(getattr(item, "callspec", None), "params", {})
    for name in getattr(item, "fixturenames", ()):
        chapter = next((c for c in CHAPTERS if c in name.split("_")), None)
        if name in ROUTE_PLAYS or name == "twelve_ladder":
            return name.split("_")[0], params[name]
        if name == "week_days":
            return params[name]
        if name == "week_days_part":
            return params[name][:2]
        if name == "two_am_part":
            return params[name][0], "whenever"
        if name == "week_part":
            return params[name][0], "typical"
        if name == "rebased_inputs":
            return params[name], "typical"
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


FULL_RUN_ONLY = frozenset({f"{c}_counts" for c in CHAPTERS} | {"week_part", "rebased_inputs"} | set(AFTER))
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


@pytest.fixture(scope="session")
def eight_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, week2(name)


@pytest.fixture(scope="session")
def eight_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = week2("typical")
    return p, verdicts.counts(p, verdicts.EIGHT, verdicts.typical_decided("eight"))


@pytest.fixture(scope="session")
def eight_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks/checks.marks), read in setup."""
    return checks2.marks(week2("typical"), first=1)


@pytest.fixture(scope="session")
def week_part(request: pytest.FixtureRequest) -> tuple[int, verdicts.Decided]:
    """(the part, what its heavy steps decide)."""
    chapter, part = request.param
    return part, verdicts.decided_in(chapter, part)


@pytest.fixture(scope="session")
def two_am_eight_run() -> tuple[Measured, Measured]:
    return verdicts.two_am()


@pytest.fixture(scope="session")
def nine_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, nine(name)


@pytest.fixture(scope="session")
def nine_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = nine("typical")
    return p, verdicts.counts(p, verdicts.NINE, verdicts.typical_decided("nine"))


@pytest.fixture(scope="session")
def nine_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks/checks.marks), read in setup."""
    return checks2.marks(nine("typical"), first=1)


@pytest.fixture(scope="session")
def two_am_nine_run() -> tuple[Measured, Measured]:
    return verdicts.two_am(0, "nine")


@pytest.fixture(scope="session")
def week_days(request: pytest.FixtureRequest) -> tuple[DayTwoPlayer, list[Counter[str]]]:
    """One chapter's route's arrivals by kind per whole calendar day after week one's, through the chapter
    (verdicts.calendar_days), counted in setup."""
    chapter, route = request.param
    p = verdicts.PLAYS[chapter](route)
    return p, verdicts.calendar_days(p)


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
def rebased_eight() -> Rebased:
    return rebased.from_saved("eight")


@pytest.fixture(scope="session")
def eleven_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, eleven(name)


@pytest.fixture(scope="session")
def eleven_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = eleven("typical")
    return p, verdicts.counts(p, verdicts.ELEVEN, verdicts.typical_decided("eleven"))


@pytest.fixture(scope="session")
def eleven_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks/checks.marks), read in setup."""
    return checks2.marks(eleven("typical"), first=1)


@pytest.fixture(scope="session")
def two_am_eleven_run() -> tuple[Measured, Measured]:
    return verdicts.two_am(0, "eleven")


@pytest.fixture(scope="session")
def rebased_nine() -> Rebased:
    return rebased.from_saved("nine")


@pytest.fixture(scope="session")
def twelve_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, twelve(name)


@pytest.fixture(scope="session")
def twelve_ladder(request: pytest.FixtureRequest) -> tuple[str, str]:
    """(route, its ladder readout: tests/ladder/readout.py), read in setup."""
    name: str = request.param
    return name, readout.route_text(name, twelve(name))


@pytest.fixture(scope="session")
def twelve_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = twelve("typical")
    return p, verdicts.counts(p, verdicts.TWELVE, verdicts.typical_decided("twelve"))


@pytest.fixture(scope="session")
def twelve_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks/checks.marks), read in setup."""
    return checks2.marks(twelve("typical"), first=1)


@pytest.fixture(scope="session")
def two_am_twelve_run() -> tuple[Measured, Measured]:
    return verdicts.two_am(0, "twelve")


@pytest.fixture(scope="session")
def rebased_eleven() -> Rebased:
    return rebased.from_saved("eleven")


@pytest.fixture(scope="session")
def rebased_twelve() -> Rebased:
    return rebased.from_saved("twelve")


@pytest.fixture(scope="session")
def twelve_cures() -> list[str]:
    """The cures gate over typical's play from B11's landing: every chip shown has a cure on offer."""
    p = twelve("typical")
    return cures.uncured(p, p.landed_at["B11"])


@pytest.fixture(scope="session")
def rebased_inputs(request: pytest.FixtureRequest) -> tuple[str, str]:
    """A chapter's saved rebased save's stamped inputs, and today's: typical's play to the chapter's end, from its
    checkpoint (rebased.todays_inputs)."""
    chapter: str = request.param
    p = verdicts.PLAYS[chapter]("typical")
    now = rebased.todays_inputs(chapter, p)
    return (ends.rebased_text(chapter).inputs if ends.available(chapter) else now), now


@pytest.fixture(scope="session")
def fifteen_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, fifteen(name)


@pytest.fixture(scope="session")
def fifteen_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = fifteen("typical")
    return p, verdicts.counts(p, verdicts.FIFTEEN, verdicts.typical_decided("fifteen"))


@pytest.fixture(scope="session")
def fifteen_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks/checks.marks), read in setup."""
    return checks2.marks(fifteen("typical"), first=1)


@pytest.fixture(scope="session")
def two_am_fifteen_run() -> tuple[Measured, Measured]:
    return verdicts.two_am(0, "fifteen")


@pytest.fixture(scope="session")
def fifteen_cures() -> list[str]:
    """The cures gate over typical's play from S4's landing: every chip shown has a cure on offer."""
    p = fifteen("typical")
    return cures.uncured(p, p.landed_at["S4"])


@pytest.fixture(scope="session")
def fifteen_worth() -> str:
    """Typical's worth readout through day fifteen (tests/worth/readout.py), read in setup."""
    return worth.text(fifteen(worth.ROUTE))


@pytest.fixture(scope="session")
def fifteen_stints() -> str:
    """The worth readout's route with its own rules (tests/worth/stints.py), read in setup."""
    return stints.text(fifteen(worth.ROUTE), worth.ROUTE)


@pytest.fixture(scope="session")
def sixteen_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, sixteen(name)


@pytest.fixture(scope="session")
def sixteen_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = sixteen("typical")
    return p, verdicts.counts(p, verdicts.SIXTEEN, verdicts.typical_decided("sixteen"))


@pytest.fixture(scope="session")
def sixteen_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks/checks.marks), read in setup."""
    return checks2.marks(sixteen("typical"), first=1)


@pytest.fixture(scope="session")
def two_am_sixteen_run() -> tuple[Measured, Measured]:
    return verdicts.two_am(0, "sixteen")


@pytest.fixture(scope="session")
def sixteen_cures() -> list[str]:
    """The cures gate over typical's play from B14's landing: every chip shown has a cure on offer."""
    p = sixteen("typical")
    return cures.uncured(p, p.landed_at["B14"])


@pytest.fixture(scope="session")
def rebased_fifteen() -> Rebased:
    return rebased.from_saved("fifteen")


@pytest.fixture(scope="session")
def eighteen_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, eighteen(name)


@pytest.fixture(scope="session")
def eighteen_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = eighteen("typical")
    return p, verdicts.counts(p, verdicts.EIGHTEEN, verdicts.typical_decided("eighteen"))


@pytest.fixture(scope="session")
def eighteen_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks/checks.marks), read in setup."""
    return checks2.marks(eighteen("typical"), first=1)


@pytest.fixture(scope="session")
def two_am_eighteen_run() -> tuple[Measured, Measured]:
    return verdicts.two_am(0, "eighteen")


@pytest.fixture(scope="session")
def eighteen_cures() -> list[str]:
    """The cures gate over typical's play from B15's landing: every chip shown has a cure on offer."""
    p = eighteen("typical")
    return cures.uncured(p, p.landed_at["B15"])


@pytest.fixture(scope="session")
def rebased_sixteen() -> Rebased:
    return rebased.from_saved("sixteen")


@pytest.fixture(scope="session")
def nineteen_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, nineteen(name)


@pytest.fixture(scope="session")
def nineteen_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = nineteen("typical")
    return p, verdicts.counts(p, verdicts.NINETEEN, verdicts.typical_decided("nineteen"))


@pytest.fixture(scope="session")
def nineteen_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks/checks.marks), read in setup."""
    return checks2.marks(nineteen("typical"), first=1)


@pytest.fixture(scope="session")
def two_am_nineteen_run() -> tuple[Measured, Measured]:
    return verdicts.two_am(0, "nineteen")


@pytest.fixture(scope="session")
def nineteen_cures() -> list[str]:
    """The cures gate over typical's play from B16's landing: every chip shown has a cure on offer."""
    p = nineteen("typical")
    return cures.uncured(p, p.landed_at["B16"])


@pytest.fixture(scope="session")
def rebased_eighteen() -> Rebased:
    return rebased.from_saved("eighteen")


@pytest.fixture(scope="session")
def twentytwo_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, twentytwo(name)


@pytest.fixture(scope="session")
def twentytwo_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = twentytwo("typical")
    return p, verdicts.counts(p, verdicts.TWENTYTWO, verdicts.typical_decided("twentytwo"))


@pytest.fixture(scope="session")
def twentytwo_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks/checks.marks), read in setup."""
    return checks2.marks(twentytwo("typical"), first=1)


@pytest.fixture(scope="session")
def two_am_twentytwo_run() -> tuple[Measured, Measured]:
    return verdicts.two_am(0, "twentytwo")


@pytest.fixture(scope="session")
def twentytwo_cures() -> list[str]:
    """The cures gate over typical's play from T13's landing: every chip shown has a cure on offer."""
    p = twentytwo("typical")
    return cures.uncured(p, p.landed_at["T13"])


@pytest.fixture(scope="session")
def rebased_nineteen() -> Rebased:
    return rebased.from_saved("nineteen")


@pytest.fixture(scope="session")
def twentythree_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, twentythree(name)


@pytest.fixture(scope="session")
def twentythree_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = twentythree("typical")
    return p, verdicts.counts(p, verdicts.TWENTYTHREE, verdicts.typical_decided("twentythree"))


@pytest.fixture(scope="session")
def twentythree_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks/checks.marks), read in setup."""
    return checks2.marks(twentythree("typical"), first=1)


@pytest.fixture(scope="session")
def two_am_twentythree_run() -> tuple[Measured, Measured]:
    return verdicts.two_am(0, "twentythree")


@pytest.fixture(scope="session")
def twentythree_cures() -> list[str]:
    """The cures gate over typical's play from B19's landing: every chip shown has a cure on offer."""
    p = twentythree("typical")
    return cures.uncured(p, p.landed_at["B19"])


@pytest.fixture(scope="session")
def rebased_twentytwo() -> Rebased:
    return rebased.from_saved("twentytwo")


@pytest.fixture(scope="session")
def twentyfive_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, twentyfive(name)


@pytest.fixture(scope="session")
def twentyfive_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = twentyfive("typical")
    return p, verdicts.counts(p, verdicts.TWENTYFIVE, verdicts.typical_decided("twentyfive"))


@pytest.fixture(scope="session")
def twentyfive_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks/checks.marks), read in setup."""
    return checks2.marks(twentyfive("typical"), first=1)


@pytest.fixture(scope="session")
def two_am_twentyfive_run() -> tuple[Measured, Measured]:
    return verdicts.two_am(0, "twentyfive")


@pytest.fixture(scope="session")
def twentyfive_cures() -> list[str]:
    """The cures gate over typical's play from B20's landing: every chip shown has a cure on offer."""
    p = twentyfive("typical")
    return cures.uncured(p, p.landed_at["B20"])


@pytest.fixture(scope="session")
def rebased_twentythree() -> Rebased:
    return rebased.from_saved("twentythree")


@pytest.fixture(scope="session")
def twentyseven_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, twentyseven(name)


@pytest.fixture(scope="session")
def twentyseven_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = twentyseven("typical")
    return p, verdicts.counts(p, verdicts.TWENTYSEVEN, verdicts.typical_decided("twentyseven"))


@pytest.fixture(scope="session")
def twentyseven_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks/checks.marks), read in setup."""
    return checks2.marks(twentyseven("typical"), first=1)


@pytest.fixture(scope="session")
def two_am_twentyseven_run() -> tuple[Measured, Measured]:
    return verdicts.two_am(0, "twentyseven")


@pytest.fixture(scope="session")
def twentyseven_cures() -> list[str]:
    """The cures gate over typical's play from B21's landing: every chip shown has a cure on offer."""
    p = twentyseven("typical")
    return cures.uncured(p, p.landed_at["B21"])


@pytest.fixture(scope="session")
def rebased_twentyfive() -> Rebased:
    return rebased.from_saved("twentyfive")



@pytest.fixture(scope="session")
def twentynine_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, twentynine(name)


@pytest.fixture(scope="session")
def twentynine_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = twentynine("typical")
    return p, verdicts.counts(p, verdicts.TWENTYNINE, verdicts.typical_decided("twentynine"))


@pytest.fixture(scope="session")
def twentynine_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks/checks.marks), read in setup."""
    return checks2.marks(twentynine("typical"), first=1)


@pytest.fixture(scope="session")
def two_am_twentynine_run() -> tuple[Measured, Measured]:
    return verdicts.two_am(0, "twentynine")


@pytest.fixture(scope="session")
def twentynine_cures() -> list[str]:
    """The cures gate over typical's play from I13's landing: every chip shown has a cure on offer."""
    p = twentynine("typical")
    return cures.uncured(p, p.landed_at["I13"])


@pytest.fixture(scope="session")
def rebased_twentyseven() -> Rebased:
    return rebased.from_saved("twentyseven")


@pytest.fixture(scope="session")
def thirty_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, thirty(name)


@pytest.fixture(scope="session")
def thirty_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = thirty("typical")
    return p, verdicts.counts(p, verdicts.THIRTY, verdicts.typical_decided("thirty"))


@pytest.fixture(scope="session")
def thirty_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks/checks.marks), read in setup."""
    return checks2.marks(thirty("typical"), first=1)


@pytest.fixture(scope="session")
def two_am_thirty_run() -> tuple[Measured, Measured]:
    return verdicts.two_am(0, "thirty")


@pytest.fixture(scope="session")
def thirty_cures() -> list[str]:
    """The cures gate over typical's play from B22's landing: every chip shown has a cure on offer."""
    p = thirty("typical")
    return cures.uncured(p, p.landed_at["B22"])


@pytest.fixture(scope="session")
def rebased_twentynine() -> Rebased:
    return rebased.from_saved("twentynine")


@pytest.fixture(scope="session")
def thirtyone_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, thirtyone(name)


@pytest.fixture(scope="session")
def thirtyone_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = thirtyone("typical")
    return p, verdicts.counts(p, verdicts.THIRTY_ONE, verdicts.typical_decided("thirtyone"))


@pytest.fixture(scope="session")
def thirtyone_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks/checks.marks), read in setup."""
    return checks2.marks(thirtyone("typical"), first=1)


@pytest.fixture(scope="session")
def two_am_thirtyone_run() -> tuple[Measured, Measured]:
    return verdicts.two_am(0, "thirtyone")


@pytest.fixture(scope="session")
def thirtyone_cures() -> list[str]:
    """The cures gate over typical's play from B23's landing: every chip shown has a cure on offer."""
    p = thirtyone("typical")
    return cures.uncured(p, p.landed_at["B23"])


@pytest.fixture(scope="session")
def rebased_thirty() -> Rebased:
    return rebased.from_saved("thirty")


@pytest.fixture(scope="session")
def thirtythree_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, thirtythree(name)


@pytest.fixture(scope="session")
def thirtythree_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = thirtythree("typical")
    return p, verdicts.counts(p, verdicts.THIRTY_THREE, verdicts.typical_decided("thirtythree"))


@pytest.fixture(scope="session")
def thirtythree_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks/checks.marks), read in setup."""
    return checks2.marks(thirtythree("typical"), first=1)


@pytest.fixture(scope="session")
def two_am_thirtythree_run() -> tuple[Measured, Measured]:
    return verdicts.two_am(0, "thirtythree")


@pytest.fixture(scope="session")
def thirtythree_cures() -> list[str]:
    """The cures gate over typical's play from B24's landing: every chip shown has a cure on offer."""
    p = thirtythree("typical")
    return cures.uncured(p, p.landed_at["B24"])


@pytest.fixture(scope="session")
def rebased_thirtyone() -> Rebased:
    return rebased.from_saved("thirtyone")


@pytest.fixture(scope="session")
def thirtysix_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, thirtysix(name)


@pytest.fixture(scope="session")
def thirtysix_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = thirtysix("typical")
    return p, verdicts.counts(p, verdicts.THIRTY_SIX, verdicts.typical_decided("thirtysix"))


@pytest.fixture(scope="session")
def thirtysix_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks/checks.marks), read in setup."""
    return checks2.marks(thirtysix("typical"), first=1)


@pytest.fixture(scope="session")
def two_am_thirtysix_run() -> tuple[Measured, Measured]:
    return verdicts.two_am(0, "thirtysix")


@pytest.fixture(scope="session")
def thirtysix_cures() -> list[str]:
    """The cures gate over typical's play from Y15's landing: every chip shown has a cure on offer."""
    p = thirtysix("typical")
    return cures.uncured(p, p.landed_at["Y15"])


@pytest.fixture(scope="session")
def rebased_thirtythree() -> Rebased:
    return rebased.from_saved("thirtythree")


@pytest.fixture(scope="session")
def thirtyseven_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, thirtyseven(name)


@pytest.fixture(scope="session")
def thirtyseven_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = thirtyseven("typical")
    return p, verdicts.counts(p, verdicts.THIRTY_SEVEN, verdicts.typical_decided("thirtyseven"))


@pytest.fixture(scope="session")
def thirtyseven_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks/checks.marks), read in setup."""
    return checks2.marks(thirtyseven("typical"), first=1)


@pytest.fixture(scope="session")
def two_am_thirtyseven_run() -> tuple[Measured, Measured]:
    return verdicts.two_am(0, "thirtyseven")


@pytest.fixture(scope="session")
def thirtyseven_cures() -> list[str]:
    """The cures gate over typical's play from B26's landing: every chip shown has a cure on offer."""
    p = thirtyseven("typical")
    return cures.uncured(p, p.landed_at["B26"])


@pytest.fixture(scope="session")
def rebased_thirtysix() -> Rebased:
    return rebased.from_saved("thirtysix")


@pytest.fixture(scope="session")
def thirtyeight_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, thirtyeight(name)


@pytest.fixture(scope="session")
def thirtyeight_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = thirtyeight("typical")
    return p, verdicts.counts(p, verdicts.THIRTY_EIGHT, verdicts.typical_decided("thirtyeight"))


@pytest.fixture(scope="session")
def thirtyeight_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks.marks), read in setup."""
    return checks2.marks(thirtyeight("typical"), first=1)


@pytest.fixture(scope="session")
def two_am_thirtyeight_run() -> tuple[Measured, Measured]:
    return verdicts.two_am(0, "thirtyeight")


@pytest.fixture(scope="session")
def thirtyeight_cures() -> list[str]:
    """The cures gate over typical's play from B27's landing: every chip shown has a cure on offer."""
    p = thirtyeight("typical")
    return cures.uncured(p, p.landed_at["B27"])


@pytest.fixture(scope="session")
def rebased_thirtyseven() -> Rebased:
    return rebased.from_saved("thirtyseven")


@pytest.fixture(scope="session")
def thirtynine_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, thirtynine(name)


@pytest.fixture(scope="session")
def thirtynine_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = thirtynine("typical")
    return p, verdicts.counts(p, verdicts.THIRTY_NINE, verdicts.typical_decided("thirtynine"))


@pytest.fixture(scope="session")
def thirtynine_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks.marks), read in setup."""
    return checks2.marks(thirtynine("typical"), first=1)


@pytest.fixture(scope="session")
def two_am_thirtynine_run() -> tuple[Measured, Measured]:
    return verdicts.two_am(0, "thirtynine")


@pytest.fixture(scope="session")
def thirtynine_cures() -> list[str]:
    """The cures gate over typical's play from B28's landing: every chip shown has a cure on offer."""
    p = thirtynine("typical")
    return cures.uncured(p, p.landed_at["B28"])


@pytest.fixture(scope="session")
def rebased_thirtyeight() -> Rebased:
    return rebased.from_saved("thirtyeight")


@pytest.fixture(scope="session")
def fortythree_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, fortythree(name)


@pytest.fixture(scope="session")
def fortythree_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = fortythree("typical")
    return p, verdicts.counts(p, verdicts.FORTY_THREE, verdicts.typical_decided("fortythree"))


@pytest.fixture(scope="session")
def fortythree_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks.marks), read in setup."""
    return checks2.marks(fortythree("typical"), first=1)


@pytest.fixture(scope="session")
def two_am_fortythree_run() -> tuple[Measured, Measured]:
    return verdicts.two_am(0, "fortythree")


@pytest.fixture(scope="session")
def fortythree_cures() -> list[str]:
    """The cures gate over typical's play from X15's landing: every chip shown has a cure on offer."""
    p = fortythree("typical")
    return cures.uncured(p, p.landed_at["X15"])


@pytest.fixture(scope="session")
def rebased_thirtynine() -> Rebased:
    return rebased.from_saved("thirtynine")


@pytest.fixture(scope="session")
def fortyfour_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, fortyfour(name)


@pytest.fixture(scope="session")
def fortyfour_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = fortyfour("typical")
    return p, verdicts.counts(p, verdicts.FORTY_FOUR, verdicts.typical_decided("fortyfour"))


@pytest.fixture(scope="session")
def fortyfour_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks.marks), read in setup."""
    return checks2.marks(fortyfour("typical"), first=1)


@pytest.fixture(scope="session")
def two_am_fortyfour_run() -> tuple[Measured, Measured]:
    return verdicts.two_am(0, "fortyfour")


@pytest.fixture(scope="session")
def fortyfour_cures() -> list[str]:
    """The cures gate over typical's play from B30's landing: every chip shown has a cure on offer."""
    p = fortyfour("typical")
    return cures.uncured(p, p.landed_at["B30"])


@pytest.fixture(scope="session")
def rebased_fortythree() -> Rebased:
    return rebased.from_saved("fortythree")


@pytest.fixture(scope="session")
def fortyfive_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, fortyfive(name)


@pytest.fixture(scope="session")
def fortyfive_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = fortyfive("typical")
    return p, verdicts.counts(p, verdicts.FORTY_FIVE, verdicts.typical_decided("fortyfive"))


@pytest.fixture(scope="session")
def fortyfive_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks.marks), read in setup."""
    return checks2.marks(fortyfive("typical"), first=1)


@pytest.fixture(scope="session")
def two_am_fortyfive_run() -> tuple[Measured, Measured]:
    return verdicts.two_am(0, "fortyfive")


@pytest.fixture(scope="session")
def fortyfive_cures() -> list[str]:
    """The cures gate over typical's play from B31's landing: every chip shown has a cure on offer."""
    p = fortyfive("typical")
    return cures.uncured(p, p.landed_at["B31"])


@pytest.fixture(scope="session")
def rebased_fortyfour() -> Rebased:
    return rebased.from_saved("fortyfour")


@pytest.fixture(scope="session")
def fortysix_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, fortysix(name)


@pytest.fixture(scope="session")
def fortysix_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = fortysix("typical")
    return p, verdicts.counts(p, verdicts.FORTY_SIX, verdicts.typical_decided("fortysix"))


@pytest.fixture(scope="session")
def fortysix_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks.marks), read in setup."""
    return checks2.marks(fortysix("typical"), first=1)


@pytest.fixture(scope="session")
def two_am_fortysix_run() -> tuple[Measured, Measured]:
    return verdicts.two_am(0, "fortysix")


@pytest.fixture(scope="session")
def fortysix_cures() -> list[str]:
    """The cures gate over typical's play from B32's landing: every chip shown has a cure on offer."""
    p = fortysix("typical")
    return cures.uncured(p, p.landed_at["B32"])


@pytest.fixture(scope="session")
def rebased_fortyfive() -> Rebased:
    return rebased.from_saved("fortyfive")


@pytest.fixture(scope="session")
def fifty_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, fifty(name)


@pytest.fixture(scope="session")
def fifty_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = fifty("typical")
    return p, verdicts.counts(p, verdicts.FIFTY, verdicts.typical_decided("fifty"))


@pytest.fixture(scope="session")
def fifty_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks.marks), read in setup."""
    return checks2.marks(fifty("typical"), first=1)


@pytest.fixture(scope="session")
def two_am_fifty_run() -> tuple[Measured, Measured]:
    return verdicts.two_am(0, "fifty")


@pytest.fixture(scope="session")
def fifty_cures() -> list[str]:
    """The cures gate over typical's play from W16's landing: every chip shown has a cure on offer."""
    p = fifty("typical")
    return cures.uncured(p, p.landed_at["W16"])


@pytest.fixture(scope="session")
def rebased_fortysix() -> Rebased:
    return rebased.from_saved("fortysix")


@pytest.fixture(scope="session")
def fiftyone_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, fiftyone(name)


@pytest.fixture(scope="session")
def fiftyone_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = fiftyone("typical")
    return p, verdicts.counts(p, verdicts.FIFTY_ONE, verdicts.typical_decided("fiftyone"))


@pytest.fixture(scope="session")
def fiftyone_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks.marks), read in setup."""
    return checks2.marks(fiftyone("typical"), first=1)


@pytest.fixture(scope="session")
def two_am_fiftyone_run() -> tuple[Measured, Measured]:
    return verdicts.two_am(0, "fiftyone")


@pytest.fixture(scope="session")
def fiftyone_cures() -> list[str]:
    """The cures gate over typical's play from B34's landing: every chip shown has a cure on offer."""
    p = fiftyone("typical")
    return cures.uncured(p, p.landed_at["B34"])


@pytest.fixture(scope="session")
def rebased_fifty() -> Rebased:
    return rebased.from_saved("fifty")


@pytest.fixture(scope="session")
def fiftytwo_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, fiftytwo(name)


@pytest.fixture(scope="session")
def fiftytwo_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = fiftytwo("typical")
    return p, verdicts.counts(p, verdicts.FIFTY_TWO, verdicts.typical_decided("fiftytwo"))


@pytest.fixture(scope="session")
def fiftytwo_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks.marks), read in setup."""
    return checks2.marks(fiftytwo("typical"), first=1)


@pytest.fixture(scope="session")
def two_am_fiftytwo_run() -> tuple[Measured, Measured]:
    return verdicts.two_am(0, "fiftytwo")


@pytest.fixture(scope="session")
def fiftytwo_cures() -> list[str]:
    """The cures gate over typical's play from B35's landing: every chip shown has a cure on offer."""
    p = fiftytwo("typical")
    return cures.uncured(p, p.landed_at["B35"])


@pytest.fixture(scope="session")
def rebased_fiftyone() -> Rebased:
    return rebased.from_saved("fiftyone")


@pytest.fixture(scope="session")
def fiftythree_route(request: pytest.FixtureRequest) -> tuple[str, DayTwoPlayer]:
    name: str = request.param
    return name, fiftythree(name)


@pytest.fixture(scope="session")
def fiftythree_counts() -> tuple[DayTwoPlayer, list[counters.Counts]]:
    p = fiftythree("typical")
    return p, verdicts.counts(p, verdicts.FIFTY_THREE, verdicts.typical_decided("fiftythree"))


@pytest.fixture(scope="session")
def fiftythree_marks() -> dict[str, str]:
    """The typical route's visits marked for the readout (daytwo/checks.marks), read in setup."""
    return checks2.marks(fiftythree("typical"), first=1)


@pytest.fixture(scope="session")
def two_am_fiftythree_run() -> tuple[Measured, Measured]:
    return verdicts.two_am(0, "fiftythree")


@pytest.fixture(scope="session")
def fiftythree_cures() -> list[str]:
    """The cures gate over typical's play from B36's landing: every chip shown has a cure on offer."""
    p = fiftythree("typical")
    return cures.uncured(p, p.landed_at["B36"])


@pytest.fixture(scope="session")
def rebased_fiftytwo() -> Rebased:
    return rebased.from_saved("fiftytwo")
