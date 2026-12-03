"""Week two's readouts (report.py) reported against their committed text (tests/readout_snapshot.py): per chapter, each route's
beats, absences and calendar days, and the typical route's visits, each chapter's run in the shard its row of
checks/chapters.toml names (`readouts_in`, `visits_in`) beside the build, else its play's. The conftest orders tests reading
a route's play first and the counting's parts before the visit readouts that reuse them. A change is reported, never failed;
commit it with `python -m tests.readout_snapshot --write weektwo`."""
from collections import Counter

import pytest
from _pytest.mark import ParameterSet

from tests import readout_snapshot as rs
from tests.daythree.counters import counters
from tests.daytwo.conftest import PLAY_TIMEOUT_S
from tests.daytwo.play.player import DayTwoPlayer
from tests.weekone.report import chapter_text
from tests.weekone.verdicts import cap_lines
from tests.weektwo import pacing, report, turn_figures, verdicts
from tests.weektwo.checks import chapter_checks
from tests.weektwo.checks.chapter_checks import EDGE
from tests.weektwo.routes import CHAPTERS

pytestmark = [pytest.mark.playthrough, pytest.mark.timeout(PLAY_TIMEOUT_S)]
Route = tuple[str, DayTwoPlayer]
Counts = tuple[DayTwoPlayer, list[counters.Counts]]
Days = tuple[DayTwoPlayer, list[Counter[str]]]


def in_shard(shard: str | None) -> list[pytest.MarkDecorator]:
    return [pytest.mark.weektwo_shard(shard)] if shard else []


def readouts_in(chapter: str, route: str) -> str | None:
    """The shard a chapter's route readout runs in: the edge chapter's beside its pacing readout where that has a shard of
    its own (chapter_checks.edge_b), since both read the route's calendar days and a part counted in another shard is
    counted again; else the row's `readouts_in`, else its play's."""
    edge = chapter_checks.edge_b(route) if chapter == EDGE else None
    return edge or chapter_checks.row(chapter).get("readouts_in", {}).get(route)


def route_readouts() -> list[ParameterSet]:
    """Every chapter's route readout plays after day eight's (which has no calendar days)."""
    return [pytest.param((c, r), c, r, id=f"{c}-{r}", marks=in_shard(readouts_in(c, r)))
            for c in CHAPTERS[1:] for r in report.ROUTES]


VISITS = [pytest.param(c, c, id=c, marks=in_shard(chapter_checks.row(c).get("visits_in"))) for c in CHAPTERS]
PACING = [pytest.param((EDGE, r), r, id=r, marks=in_shard(chapter_checks.edge_b(r))) for r in report.ROUTES]
"""The whole game's pacing readout plays, through the edge chapter; typical's and whenever's beside its goals walk."""


def test_the_committed_readouts_are_the_ones_the_report_writes():
    assert rs.stray("weektwo", report.NAMES) == ([], [])


@pytest.mark.parametrize("eight_route", report.ROUTES, indirect=True)
def test_a_day_eight_route_readout_is_reported(eight_route: Route):
    name, p = eight_route
    rs.check(f"weektwo-eight-{name}", report.route_text("eight", name, p, None))


@pytest.mark.parametrize("week_days, chapter, name", route_readouts(), indirect=["week_days"])
def test_a_chapters_route_readout_is_reported(week_days: Days, chapter: str, name: str):
    rs.check(f"weektwo-{chapter}-{name}", report.route_text(chapter, name, *week_days))


def day_parts() -> list[ParameterSet]:
    """Each part of the calendar days a route readout counts (verdicts.calendar_part), placed as its readout, for the
    chapters whose row counts them in parts (checks/chapters.toml `day_parts`)."""
    return [pytest.param((c, r, k), id=f"{c}-{r}-{k}", marks=ps.marks)
            for ps in route_readouts() for c, r in [(str(ps.values[1]), str(ps.values[2]))]
            if chapter_checks.row(c).get("day_parts") for k in range(verdicts.DAY_PARTS)]


@pytest.mark.parametrize("week_days_part", day_parts(), indirect=True)
def test_a_part_of_a_routes_calendar_days_is_counted(week_days_part: int):
    assert week_days_part > 0, "the part holds a day"


@pytest.mark.parametrize("thirtynine_route", report.ROUTES, indirect=True)
def test_the_figures_at_week_sevens_turn_are_reported(thirtynine_route: Route):
    """Week seven's plan, item 12: the figures its design reads at the turn, stored as a readout CI writes from the
    saved night-42 ends."""
    name, p = thirtynine_route
    rs.check(f"weektwo-turnseven-{name}", turn_figures.text(name, p))


@pytest.mark.parametrize("week_days, name", PACING, indirect=["week_days"])
def test_the_whole_games_pacing_readout_is_reported(week_days: Days, name: str):
    p, later = week_days
    rs.check(f"weektwo-pacing-{name}", pacing.text(name, p, later))


@pytest.mark.parametrize("chapter_visits, chapter", VISITS, indirect=["chapter_visits"])
def test_a_chapters_visit_readout_is_reported(chapter_visits: tuple[Counts, dict[str, str]], chapter: str):
    (p, counts), marks = chapter_visits
    assert len(counts) >= 3, "the chapter's visits were counted"
    rs.check(f"weektwo-{chapter}", chapter_text(chapter, counts, marks, cap_lines(p, verdicts.CHAPTERS[chapter])))
