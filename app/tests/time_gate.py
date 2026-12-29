"""Per-test time gate, a plugin tests/conftest.py registers at configure time: any test whose setup + call + teardown
takes more than CEILING_S of wall clock fails, so a slow test fails CI the day it appears (docs/engineering.md, "Fast
from the start"). It applies to every collected test, present and future, except those marked `playthrough`: a whole-game simulation is
budgeted by its CI job's timeout.

Wall clock, and all three phases, because that is what a person waits on. A wait (a sleep, a production timeout, a
closed port) counts like work: give the code an injected clock or a tiny timeout, or a fake that fails at once
(tests/fake_clock.py).

A shared fixture (class, module, package or session scope) is timed on its own against FIXTURE_CEILING_S, by name, and
its setup is taken out of the test's charge: which test meets it first changes with ordering and sharding, so charging
it there would make the gate's verdict land on a different test from run to run. The same holds for pytest.ini's hang
guard: a shared fixture's setup runs under a guard of FIXTURE_CEILING_S, then the test gets a fresh one, so the first
test in a process is not killed for fixtures it shares with the rest. A playthrough's shared fixture is its play and keeps the
test's own guard. Its teardown still lands on the last
test that used it, so shared teardowns stay cheap. A fixture set up for a playthrough test is the play itself, and is
not timed. After a shared fixture is built, the heap is frozen out of the cyclic collector (`freeze_caches`), so the
next full collection does not walk that cache and charge it to whichever test is running.

A test over the ceiling is timed once more before it fails (`pytest_runtest_protocol`): runner noise on one sample
does not fail the suite, a test that is slow every time still does. The second timing runs in the same process straight
after, so under xdist each worker retimes its own tests; the summary names the ones that passed on the second timing.

CEILING_S is 4 s, FIXTURE_CEILING_S 10 s. Measured on CI (run 43347069455, both `tests` shards, `--durations-min=1`,
setup and call summed per test): the slowest test's own cost is 3.01 s, db/test_failover's silent-host wait on libpq's
connect timeout, cut to a one-second smoke test; every other phase over 1 s is a shared fixture's setup (the household
names scan at 2.17 s, session fixtures at 1.0-1.4 s). 4 s leaves headroom for a slower runner and sits under pytest.ini's
`timeout = 6`, which stays: that is the hang guard (a thread dump and the worker killed), this is the budget (an
ordinary failure naming the test), so a slow test meets this one first. 10 s is over four times the slowest shared
fixture measured. Raise neither: ask whether the test should exist, then speed it up. HELD and HELD_FIXTURES start empty and may
only shrink. A deliberately slow run (the nightly deep run, tools/silent_vanish.sh) sets TEST_CEILING_S, and with it
the fixture ceiling unless FIXTURE_CEILING_S is set too."""
import gc
import importlib
import os
import time
from collections.abc import Generator

import pytest
from _pytest.runner import runtestprotocol
from pluggy import Result

from tests.plays import PLAY_FIXTURES

CEILING_S = float(os.environ.get("TEST_CEILING_S", "4.0"))
FIXTURE_CEILING_S = float(os.environ.get("FIXTURE_CEILING_S", str(max(10.0, CEILING_S))))
HELD: frozenset[str] = frozenset()
HELD_FIXTURES: frozenset[str] = frozenset()
SPENT_KEY = pytest.StashKey[float]()
SHARED_KEY = pytest.StashKey[float]()
OVER_KEY = pytest.StashKey[float]()
SLOW_ONCE = "time_gate_slow_once"


class Shared:
    """The test being set up, and the seconds spent setting up shared fixtures, outermost only, so a shared fixture
    that requests another is not subtracted twice."""

    item: pytest.Item | None = None
    depth = 0
    total = 0.0


def too_slow(nodeid: str, wall_s: float) -> bool:
    return wall_s > CEILING_S and nodeid not in HELD


def fixture_too_slow(name: str, wall_s: float) -> bool:
    return wall_s > FIXTURE_CEILING_S and name not in HELD_FIXTURES


def timed(item: pytest.Item | None) -> bool:
    """Every test but a whole-game simulation (the `playthrough` marker), which its CI job's timeout budgets."""
    return item is None or item.get_closest_marker("playthrough") is None


def guards_fixture(item: pytest.Item | None, name: str) -> bool:
    """A shared fixture's setup gets a guard of its own for every timed test, and for a playthrough under pytest.ini's
    guard when the fixture is not a play (tests/plays.py): a play is the test's own cost, but the content a session
    loads for the first reader is not, and which playthrough reads first changes with the selection."""
    if timed(item):
        return True
    return item is not None and name not in PLAY_FIXTURES and item.get_closest_marker("timeout") is None


def charge(item: pytest.Item, seconds: float) -> float:
    """Adds one phase's wall seconds to the test's total; the total so far."""
    total = item.stash.get(SPENT_KEY, 0.0) + seconds
    item.stash[SPENT_KEY] = total
    return total


def freeze_caches() -> None:
    """Park everything alive out of the collector's reach, after collecting the garbage. A cache a shared fixture just
    built would otherwise sit in the young-to-old heap, and the next full pass would walk it (about 1.2 s)."""
    gc.collect()
    gc.freeze()


def pytest_configure(config: pytest.Config) -> None:
    """pytest-timeout's thread method kills the process with a stack dump that names no test, and a `-q` log lists none,
    so the kill says which test it interrupted first."""
    if not config.pluginmanager.has_plugin("timeout"):
        return
    timeout = importlib.import_module("pytest_timeout")
    kill = getattr(timeout, "timeout_timer")

    def named(item: pytest.Item, settings: object) -> None:
        writer = item.config.get_terminal_writer()
        writer.line(f"hang guard: {item.nodeid} ran past {getattr(settings, 'timeout', '?')}s")
        writer.flush()
        kill(item, settings)

    setattr(timeout, "timeout_timer", named)


def pytest_collection_finish(session: pytest.Session) -> None:
    """Park what collection built out of the cyclic collector's reach, so a test's collections cost what its own
    objects cost, not the whole suite's heap."""
    freeze_caches()


@pytest.hookimpl(hookwrapper=True)
def pytest_fixture_setup(fixturedef: pytest.FixtureDef[object]) -> Generator[None, None, None]:
    if fixturedef.scope == "function":
        yield
        return
    guarded = Shared.item if Shared.depth == 0 and guards_fixture(Shared.item, fixturedef.argname) else None
    if guarded:
        rearm_hang_guard(guarded, FIXTURE_CEILING_S)
    Shared.depth += 1
    start = time.perf_counter()
    try:
        yield
        freeze_caches()
    finally:
        spent = time.perf_counter() - start
        Shared.depth -= 1
        if Shared.depth == 0:
            Shared.total += spent
        if guarded:
            rearm_hang_guard(guarded)
    if timed(Shared.item) and fixture_too_slow(fixturedef.argname, spent):
        pytest.fail(f"fixture {fixturedef.argname} ({fixturedef.scope} scope) took {spent:.2f}s to set up, over the "
                    f"{FIXTURE_CEILING_S}s shared-fixture ceiling (tests/time_gate.py): make it cheaper", pytrace=False)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_setup(item: pytest.Item) -> Generator[None, None, None]:
    Shared.item, before = item, Shared.total
    try:
        yield
    finally:
        item.stash[SHARED_KEY] = Shared.total - before
        Shared.item = None


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo[None]) -> Generator[None, Result[pytest.TestReport], None]:
    outcome = yield
    report = outcome.get_result()
    own = call.duration - (item.stash.get(SHARED_KEY, 0.0) if call.when == "setup" else 0.0)
    spent = charge(item, own)
    if report.when == "teardown" and report.passed and timed(item) and too_slow(item.nodeid, spent):
        item.stash[OVER_KEY] = spent
        report.outcome = "failed"
        report.longrepr = (f"{item.nodeid} took {spent:.2f}s of wall clock with its setup and teardown (shared "
                           f"fixtures timed on their own), over the {CEILING_S}s per-test ceiling (tests/time_gate.py): "
                           f"delete it if nothing would break unnoticed without it, else make it faster; splitting it saves nothing")


def rearm_hang_guard(item: pytest.Item, seconds: float | None = None) -> None:
    """pytest-timeout's timer covers the whole protocol, so a second timing gets the full guard of its own, and a shared
    fixture's setup one of its own (`seconds`)."""
    hook = item.config.pluginmanager.hook
    if item.config.pluginmanager.has_plugin("timeout"):
        settings = importlib.import_module("pytest_timeout")._get_item_settings(item)
        if settings.timeout and not settings.func_only:
            hook.pytest_timeout_cancel_timer(item=item)
            hook.pytest_timeout_set_timer(item=item, settings=settings if seconds is None else settings._replace(timeout=seconds))


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_protocol(item: pytest.Item, nextitem: pytest.Item | None) -> bool | None:
    """One noisy sample does not fail a test: a test that passes but for the ceiling is timed once more, in the same
    worker straight after (its fixtures set up and torn down again, shared ones kept for `nextitem`). It fails only if
    the second timing is over too; if the second is under, it passes and the summary names the first sample. Real
    failures, fixture ceilings and playthroughs are never retimed. Each xdist worker retimes its own test, so the verdict
    is made where the test ran and the report that reaches the controller is the second timing's."""
    if not timed(item):
        return None
    hook = item.ihook
    hook.pytest_runtest_logstart(nodeid=item.nodeid, location=item.location)
    reports = runtestprotocol(item, nextitem=nextitem, log=False)
    first = item.stash.get(OVER_KEY, None)
    if first is not None:
        del item.stash[OVER_KEY]
        if SPENT_KEY in item.stash:
            del item.stash[SPENT_KEY]
        rearm_hang_guard(item)
        reports = runtestprotocol(item, nextitem=nextitem, log=False)
        if OVER_KEY not in item.stash:
            call = next((r for r in reports if r.when == "call"), reports[-1])
            call.user_properties.append((SLOW_ONCE, f"{first:.2f}"))
    for report in reports:
        hook.pytest_runtest_logreport(report=report)
    hook.pytest_runtest_logfinish(nodeid=item.nodeid, location=item.location)
    return True


def pytest_terminal_summary(terminalreporter: pytest.TerminalReporter) -> None:
    """The tests that were over the ceiling on their first timing and under on the second: slow, not failed."""
    slow = [(r.nodeid, v) for r in terminalreporter.stats.get("passed", []) for k, v in r.user_properties
            if k == SLOW_ONCE]
    if slow:
        terminalreporter.section("time gate: slow once, passed on a second timing")
        for nodeid, first in slow:
            terminalreporter.write_line(f"{nodeid}: {first}s the first time, under {CEILING_S}s the second")
