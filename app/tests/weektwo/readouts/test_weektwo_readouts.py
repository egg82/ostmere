"""Week two's readouts (report.py) reported against their committed text (tests/readout_snapshot.py): per chapter, each route's
beats, absences and calendar days, and the typical route's visits. The conftest orders tests reading a route's play
first and the counting's parts before the visit readouts that reuse them. A change is reported, never failed; commit it with
`python -m tests.readout_snapshot --write weektwo`."""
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

pytestmark = [pytest.mark.playthrough, pytest.mark.timeout(PLAY_TIMEOUT_S)]
Route = tuple[str, DayTwoPlayer]
Counts = tuple[DayTwoPlayer, list[counters.Counts]]
Days = tuple[DayTwoPlayer, list[Counter[str]]]


def test_the_committed_readouts_are_the_ones_the_report_writes():
    assert rs.stray("weektwo", report.NAMES) == ([], [])


@pytest.mark.parametrize("eight_route", report.ROUTES, indirect=True)
def test_a_day_eight_route_readout_is_reported(eight_route: Route):
    name, p = eight_route
    rs.check(f"weektwo-eight-{name}", report.route_text("eight", name, p, None))


@pytest.mark.parametrize("week_days, name", [(("nine", r), r) for r in report.ROUTES], indirect=["week_days"],
                         ids=report.ROUTES)
def test_a_day_nine_route_readout_is_reported(week_days: Days, name: str):
    rs.check(f"weektwo-nine-{name}", report.route_text("nine", name, *week_days))


@pytest.mark.parametrize("week_days, name", [(("eleven", r), r) for r in report.ROUTES], indirect=["week_days"],
                         ids=report.ROUTES)
def test_a_day_eleven_route_readout_is_reported(week_days: Days, name: str):
    rs.check(f"weektwo-eleven-{name}", report.route_text("eleven", name, *week_days))


@pytest.mark.parametrize("week_days, name", [(("twelve", r), r) for r in report.ROUTES], indirect=["week_days"],
                         ids=report.ROUTES)
def test_a_day_twelve_route_readout_is_reported(week_days: Days, name: str):
    rs.check(f"weektwo-twelve-{name}", report.route_text("twelve", name, *week_days))


@pytest.mark.parametrize("week_days, name", [(("fifteen", r), r) for r in report.ROUTES], indirect=["week_days"],
                         ids=report.ROUTES)
def test_a_day_fifteen_route_readout_is_reported(week_days: Days, name: str):
    rs.check(f"weektwo-fifteen-{name}", report.route_text("fifteen", name, *week_days))


@pytest.mark.parametrize("week_days, name", [(("sixteen", r), r) for r in report.ROUTES], indirect=["week_days"],
                         ids=report.ROUTES)
def test_a_day_sixteen_route_readout_is_reported(week_days: Days, name: str):
    rs.check(f"weektwo-sixteen-{name}", report.route_text("sixteen", name, *week_days))


@pytest.mark.parametrize("week_days, name", [(("eighteen", r), r) for r in report.ROUTES], indirect=["week_days"],
                         ids=report.ROUTES)
def test_a_day_eighteen_route_readout_is_reported(week_days: Days, name: str):
    rs.check(f"weektwo-eighteen-{name}", report.route_text("eighteen", name, *week_days))


@pytest.mark.parametrize("week_days, name", [(("nineteen", r), r) for r in report.ROUTES], indirect=["week_days"],
                         ids=report.ROUTES)
def test_a_day_nineteen_route_readout_is_reported(week_days: Days, name: str):
    rs.check(f"weektwo-nineteen-{name}", report.route_text("nineteen", name, *week_days))


@pytest.mark.parametrize("week_days, name", [(("twentytwo", r), r) for r in report.ROUTES], indirect=["week_days"],
                         ids=report.ROUTES)
def test_a_day_twenty_two_route_readout_is_reported(week_days: Days, name: str):
    rs.check(f"weektwo-twentytwo-{name}", report.route_text("twentytwo", name, *week_days))


@pytest.mark.parametrize("week_days, name", [(("twentythree", r), r) for r in report.ROUTES], indirect=["week_days"],
                         ids=report.ROUTES)
def test_a_day_twenty_three_route_readout_is_reported(week_days: Days, name: str):
    rs.check(f"weektwo-twentythree-{name}", report.route_text("twentythree", name, *week_days))


@pytest.mark.parametrize("week_days, name", [(("twentyfive", r), r) for r in report.ROUTES], indirect=["week_days"],
                         ids=report.ROUTES)
def test_a_day_twenty_five_route_readout_is_reported(week_days: Days, name: str):
    rs.check(f"weektwo-twentyfive-{name}", report.route_text("twentyfive", name, *week_days))


@pytest.mark.parametrize("week_days, name", [(("twentyseven", r), r) for r in report.ROUTES], indirect=["week_days"],
                         ids=report.ROUTES)
def test_a_day_twenty_seven_route_readout_is_reported(week_days: Days, name: str):
    rs.check(f"weektwo-twentyseven-{name}", report.route_text("twentyseven", name, *week_days))


@pytest.mark.parametrize("week_days, name", [(("twentynine", r), r) for r in report.ROUTES], indirect=["week_days"],
                         ids=report.ROUTES)
def test_a_day_twenty_nine_route_readout_is_reported(week_days: Days, name: str):
    rs.check(f"weektwo-twentynine-{name}", report.route_text("twentynine", name, *week_days))


@pytest.mark.parametrize("week_days, name", [(("thirty", r), r) for r in report.ROUTES], indirect=["week_days"],
                         ids=report.ROUTES)
def test_a_day_thirty_route_readout_is_reported(week_days: Days, name: str):
    rs.check(f"weektwo-thirty-{name}", report.route_text("thirty", name, *week_days))


@pytest.mark.parametrize("week_days, name", [(("thirtyone", r), r) for r in report.ROUTES], indirect=["week_days"],
                         ids=report.ROUTES)
def test_a_day_thirty_one_route_readout_is_reported(week_days: Days, name: str):
    rs.check(f"weektwo-thirtyone-{name}", report.route_text("thirtyone", name, *week_days))


def thirty_three(in_b: dict[str, str]) -> list[ParameterSet]:
    """Day thirty-three's readout plays; those of `in_b`'s routes run in the named shard, which also runs the goals walk that
    builds the play (checks/test_weektwo_goals.py), so a readout's setup is not on top of the build's (a 600 s ceiling)."""
    return [pytest.param(("thirtythree", r), r, id=r, marks=[pytest.mark.weektwo_shard(in_b[r])] if r in in_b else [])
            for r in report.ROUTES]


THIRTY_THREE_ROUTES = thirty_three({"whenever": "thirtythree-whenever-b"})


def thirty_six(in_b: dict[str, str]) -> list[ParameterSet]:
    """Day thirty-six's readout plays, placed as day thirty-three's (`thirty_three`): those of `in_b`'s routes in the named
    shard, beside the goals walk that builds the play."""
    return [pytest.param(("thirtysix", r), r, id=r, marks=[pytest.mark.weektwo_shard(in_b[r])] if r in in_b else [])
            for r in report.ROUTES]


THIRTY_SIX_ROUTES = thirty_six({"whenever": "thirtysix-whenever-b"})


def thirty_seven(in_b: dict[str, str]) -> list[ParameterSet]:
    """Day thirty-seven's readout plays, placed as day thirty-six's (`thirty_six`)."""
    return [pytest.param(("thirtyseven", r), r, id=r, marks=[pytest.mark.weektwo_shard(in_b[r])] if r in in_b else [])
            for r in report.ROUTES]


THIRTY_SEVEN_ROUTES = thirty_seven({"whenever": "thirtyseven-whenever-b"})


def thirty_eight(in_b: dict[str, str]) -> list[ParameterSet]:
    """Day thirty-eight's readout plays, placed as day thirty-six's (`thirty_six`)."""
    return [pytest.param(("thirtyeight", r), r, id=r, marks=[pytest.mark.weektwo_shard(in_b[r])] if r in in_b else [])
            for r in report.ROUTES]


THIRTY_EIGHT_ROUTES = thirty_eight({"whenever": "thirtyeight-whenever-b"})


def thirty_nine(in_b: dict[str, str]) -> list[ParameterSet]:
    """Day thirty-nine's readout plays, placed as day thirty-six's (`thirty_six`)."""
    return [pytest.param(("thirtynine", r), r, id=r, marks=[pytest.mark.weektwo_shard(in_b[r])] if r in in_b else [])
            for r in report.ROUTES]


THIRTY_NINE_ROUTES = thirty_nine({"whenever": "thirtynine-whenever-b"})


def forty_three(in_b: dict[str, str]) -> list[ParameterSet]:
    """Day forty-three's readout plays, placed as day thirty-six's (`thirty_six`)."""
    return [pytest.param(("fortythree", r), r, id=r, marks=[pytest.mark.weektwo_shard(in_b[r])] if r in in_b else [])
            for r in report.ROUTES]


FORTY_THREE_ROUTES = forty_three({"whenever": "fortythree-whenever-b"})


def forty_four(in_b: dict[str, str]) -> list[ParameterSet]:
    """Day forty-four's readout plays, placed as day thirty-six's (`thirty_six`)."""
    return [pytest.param(("fortyfour", r), r, id=r, marks=[pytest.mark.weektwo_shard(in_b[r])] if r in in_b else [])
            for r in report.ROUTES]


FORTY_FOUR_ROUTES = forty_four({"whenever": "fortyfour-whenever-b"})


def forty_five(in_b: dict[str, str]) -> list[ParameterSet]:
    """Day forty-five's readout plays, placed as day thirty-six's (`thirty_six`)."""
    return [pytest.param(("fortyfive", r), r, id=r, marks=[pytest.mark.weektwo_shard(in_b[r])] if r in in_b else [])
            for r in report.ROUTES]


FORTY_FIVE_ROUTES = forty_five({"whenever": "fortyfive-whenever-b"})


def forty_six(in_b: dict[str, str]) -> list[ParameterSet]:
    """Day forty-six's readout plays, placed as day thirty-six's (`thirty_six`)."""
    return [pytest.param(("fortysix", r), r, id=r, marks=[pytest.mark.weektwo_shard(in_b[r])] if r in in_b else [])
            for r in report.ROUTES]


FORTY_SIX_ROUTES = forty_six({"whenever": "fortysix-whenever-b"})


def fifty(in_b: dict[str, str]) -> list[ParameterSet]:
    """Day fifty's readout plays, placed as day thirty-six's (`thirty_six`)."""
    return [pytest.param(("fifty", r), r, id=r, marks=[pytest.mark.weektwo_shard(in_b[r])] if r in in_b else [])
            for r in report.ROUTES]


FIFTY_ROUTES = fifty({"whenever": "fifty-whenever-b"})


def fifty_one(in_b: dict[str, str]) -> list[ParameterSet]:
    """Day fifty-one's readout plays, placed as day thirty-six's (`thirty_six`)."""
    return [pytest.param(("fiftyone", r), r, id=r, marks=[pytest.mark.weektwo_shard(in_b[r])] if r in in_b else [])
            for r in report.ROUTES]


FIFTY_ONE_ROUTES = fifty_one({"whenever": "fiftyone-whenever-b"})


def fifty_two(in_b: dict[str, str]) -> list[ParameterSet]:
    """Day fifty-two's readout plays, placed as day thirty-six's (`thirty_six`)."""
    return [pytest.param(("fiftytwo", r), r, id=r, marks=[pytest.mark.weektwo_shard(in_b[r])] if r in in_b else [])
            for r in report.ROUTES]


FIFTY_TWO_ROUTES = fifty_two({"whenever": "fiftytwo-whenever-b"})


def fifty_three(in_b: dict[str, str]) -> list[ParameterSet]:
    """Day fifty-three's readout plays, placed as day thirty-six's (`thirty_six`)."""
    return [pytest.param(("fiftythree", r), r, id=r, marks=[pytest.mark.weektwo_shard(in_b[r])] if r in in_b else [])
            for r in report.ROUTES]


FIFTY_THREE_ROUTES = fifty_three({"whenever": "fiftythree-whenever-b"})
FIFTY_THREE_PACING = fifty_three({"typical": "fiftythree-typical-b", "whenever": "fiftythree-whenever-b"})


def day_parts(chapter: str, readouts: list[ParameterSet]) -> list[ParameterSet]:
    """Each part of the calendar days `chapter`'s route readouts count (verdicts.calendar_part), placed as its readout."""
    return [pytest.param((chapter, str(ps.values[1]), k), id=f"{chapter}-{ps.values[1]}-{k}", marks=ps.marks)
            for ps in readouts for k in range(verdicts.DAY_PARTS)]


DAY_PARTS = [*day_parts("fifty", FIFTY_ROUTES), *day_parts("fiftyone", FIFTY_ONE_ROUTES),
             *day_parts("fiftytwo", FIFTY_TWO_ROUTES), *day_parts("fiftythree", FIFTY_THREE_ROUTES)]


@pytest.mark.parametrize("week_days_part", DAY_PARTS, indirect=True)
def test_a_part_of_a_routes_calendar_days_is_counted(week_days_part: int):
    assert week_days_part > 0, "the part holds a day"


@pytest.mark.parametrize("week_days, name", THIRTY_THREE_ROUTES, indirect=["week_days"])
def test_a_day_thirty_three_route_readout_is_reported(week_days: Days, name: str):
    rs.check(f"weektwo-thirtythree-{name}", report.route_text("thirtythree", name, *week_days))


@pytest.mark.parametrize("week_days, name", THIRTY_SIX_ROUTES, indirect=["week_days"])
def test_a_day_thirty_six_route_readout_is_reported(week_days: Days, name: str):
    rs.check(f"weektwo-thirtysix-{name}", report.route_text("thirtysix", name, *week_days))


@pytest.mark.parametrize("week_days, name", THIRTY_SEVEN_ROUTES, indirect=["week_days"])
def test_a_day_thirty_seven_route_readout_is_reported(week_days: Days, name: str):
    rs.check(f"weektwo-thirtyseven-{name}", report.route_text("thirtyseven", name, *week_days))


@pytest.mark.parametrize("week_days, name", THIRTY_EIGHT_ROUTES, indirect=["week_days"])
def test_a_day_thirty_eight_route_readout_is_reported(week_days: Days, name: str):
    rs.check(f"weektwo-thirtyeight-{name}", report.route_text("thirtyeight", name, *week_days))


@pytest.mark.parametrize("week_days, name", THIRTY_NINE_ROUTES, indirect=["week_days"])
def test_a_day_thirty_nine_route_readout_is_reported(week_days: Days, name: str):
    rs.check(f"weektwo-thirtynine-{name}", report.route_text("thirtynine", name, *week_days))


@pytest.mark.parametrize("week_days, name", FORTY_THREE_ROUTES, indirect=["week_days"])
def test_a_day_forty_three_route_readout_is_reported(week_days: Days, name: str):
    rs.check(f"weektwo-fortythree-{name}", report.route_text("fortythree", name, *week_days))


@pytest.mark.parametrize("thirtynine_route", report.ROUTES, indirect=True)
def test_the_figures_at_week_sevens_turn_are_reported(thirtynine_route: Route):
    """Week seven's plan, item 12: the figures its design reads at the turn, stored as a readout CI writes from the
    saved night-42 ends."""
    name, p = thirtynine_route
    rs.check(f"weektwo-turnseven-{name}", turn_figures.text(name, p))


@pytest.mark.parametrize("week_days, name", FORTY_FOUR_ROUTES, indirect=["week_days"])
def test_a_day_forty_four_route_readout_is_reported(week_days: Days, name: str):
    rs.check(f"weektwo-fortyfour-{name}", report.route_text("fortyfour", name, *week_days))


@pytest.mark.parametrize("week_days, name", FORTY_FIVE_ROUTES, indirect=["week_days"])
def test_a_day_forty_five_route_readout_is_reported(week_days: Days, name: str):
    rs.check(f"weektwo-fortyfive-{name}", report.route_text("fortyfive", name, *week_days))


@pytest.mark.parametrize("week_days, name", FORTY_SIX_ROUTES, indirect=["week_days"])
def test_a_day_forty_six_route_readout_is_reported(week_days: Days, name: str):
    rs.check(f"weektwo-fortysix-{name}", report.route_text("fortysix", name, *week_days))


@pytest.mark.parametrize("week_days, name", FIFTY_ROUTES, indirect=["week_days"])
def test_a_day_fifty_route_readout_is_reported(week_days: Days, name: str):
    rs.check(f"weektwo-fifty-{name}", report.route_text("fifty", name, *week_days))


@pytest.mark.parametrize("week_days, name", FIFTY_ONE_ROUTES, indirect=["week_days"])
def test_a_day_fifty_one_route_readout_is_reported(week_days: Days, name: str):
    rs.check(f"weektwo-fiftyone-{name}", report.route_text("fiftyone", name, *week_days))


@pytest.mark.parametrize("week_days, name", FIFTY_TWO_ROUTES, indirect=["week_days"])
def test_a_day_fifty_two_route_readout_is_reported(week_days: Days, name: str):
    rs.check(f"weektwo-fiftytwo-{name}", report.route_text("fiftytwo", name, *week_days))


@pytest.mark.parametrize("week_days, name", FIFTY_THREE_ROUTES, indirect=["week_days"])
def test_a_day_fifty_three_route_readout_is_reported(week_days: Days, name: str):
    rs.check(f"weektwo-fiftythree-{name}", report.route_text("fiftythree", name, *week_days))


@pytest.mark.parametrize("week_days, name", FIFTY_THREE_PACING, indirect=["week_days"])
def test_the_whole_games_pacing_readout_is_reported(week_days: Days, name: str):
    p, later = week_days
    rs.check(f"weektwo-pacing-{name}", pacing.text(name, p, later))


def test_day_eights_visit_readout_is_reported(eight_counts: Counts, eight_marks: dict[str, str]):
    assert len(eight_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-eight", chapter_text("eight", eight_counts[1], eight_marks, cap_lines(eight_counts[0], verdicts.CHAPTERS["eight"])))


def test_day_nines_visit_readout_is_reported(nine_counts: Counts, nine_marks: dict[str, str]):
    assert len(nine_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-nine", chapter_text("nine", nine_counts[1], nine_marks, cap_lines(nine_counts[0], verdicts.CHAPTERS["nine"])))


def test_day_elevens_visit_readout_is_reported(eleven_counts: Counts, eleven_marks: dict[str, str]):
    assert len(eleven_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-eleven", chapter_text("eleven", eleven_counts[1], eleven_marks, cap_lines(eleven_counts[0], verdicts.CHAPTERS["eleven"])))


def test_day_twelves_visit_readout_is_reported(twelve_counts: Counts, twelve_marks: dict[str, str]):
    assert len(twelve_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-twelve", chapter_text("twelve", twelve_counts[1], twelve_marks, cap_lines(twelve_counts[0], verdicts.CHAPTERS["twelve"])))


def test_day_fifteens_visit_readout_is_reported(fifteen_counts: Counts, fifteen_marks: dict[str, str]):
    assert len(fifteen_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-fifteen", chapter_text("fifteen", fifteen_counts[1], fifteen_marks, cap_lines(fifteen_counts[0], verdicts.CHAPTERS["fifteen"])))


def test_day_sixteens_visit_readout_is_reported(sixteen_counts: Counts, sixteen_marks: dict[str, str]):
    assert len(sixteen_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-sixteen", chapter_text("sixteen", sixteen_counts[1], sixteen_marks, cap_lines(sixteen_counts[0], verdicts.CHAPTERS["sixteen"])))


def test_day_eighteens_visit_readout_is_reported(eighteen_counts: Counts, eighteen_marks: dict[str, str]):
    assert len(eighteen_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-eighteen", chapter_text("eighteen", eighteen_counts[1], eighteen_marks, cap_lines(eighteen_counts[0], verdicts.CHAPTERS["eighteen"])))


def test_day_nineteens_visit_readout_is_reported(nineteen_counts: Counts, nineteen_marks: dict[str, str]):
    assert len(nineteen_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-nineteen", chapter_text("nineteen", nineteen_counts[1], nineteen_marks, cap_lines(nineteen_counts[0], verdicts.CHAPTERS["nineteen"])))


def test_day_twenty_twos_visit_readout_is_reported(twentytwo_counts: Counts, twentytwo_marks: dict[str, str]):
    assert len(twentytwo_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-twentytwo", chapter_text("twentytwo", twentytwo_counts[1], twentytwo_marks,
                                               cap_lines(twentytwo_counts[0], verdicts.CHAPTERS["twentytwo"])))


def test_day_twenty_threes_visit_readout_is_reported(twentythree_counts: Counts, twentythree_marks: dict[str, str]):
    assert len(twentythree_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-twentythree", chapter_text("twentythree", twentythree_counts[1], twentythree_marks,
                                                 cap_lines(twentythree_counts[0], verdicts.CHAPTERS["twentythree"])))


def test_day_twenty_fives_visit_readout_is_reported(twentyfive_counts: Counts, twentyfive_marks: dict[str, str]):
    assert len(twentyfive_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-twentyfive", chapter_text("twentyfive", twentyfive_counts[1], twentyfive_marks,
                                                cap_lines(twentyfive_counts[0], verdicts.CHAPTERS["twentyfive"])))


def test_day_twenty_sevens_visit_readout_is_reported(twentyseven_counts: Counts, twentyseven_marks: dict[str, str]):
    assert len(twentyseven_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-twentyseven", chapter_text("twentyseven", twentyseven_counts[1], twentyseven_marks,
                                                 cap_lines(twentyseven_counts[0], verdicts.CHAPTERS["twentyseven"])))


def test_day_twenty_nines_visit_readout_is_reported(twentynine_counts: Counts, twentynine_marks: dict[str, str]):
    assert len(twentynine_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-twentynine", chapter_text("twentynine", twentynine_counts[1], twentynine_marks,
                                                cap_lines(twentynine_counts[0], verdicts.CHAPTERS["twentynine"])))


def test_day_thirtys_visit_readout_is_reported(thirty_counts: Counts, thirty_marks: dict[str, str]):
    assert len(thirty_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-thirty", chapter_text("thirty", thirty_counts[1], thirty_marks,
                                            cap_lines(thirty_counts[0], verdicts.CHAPTERS["thirty"])))


def test_day_thirty_ones_visit_readout_is_reported(thirtyone_counts: Counts, thirtyone_marks: dict[str, str]):
    assert len(thirtyone_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-thirtyone", chapter_text("thirtyone", thirtyone_counts[1], thirtyone_marks,
                                               cap_lines(thirtyone_counts[0], verdicts.CHAPTERS["thirtyone"])))


@pytest.mark.weektwo_shard("thirtythree-typical-b")
def test_day_thirty_threes_visit_readout_is_reported(thirtythree_counts: Counts, thirtythree_marks: dict[str, str]):
    assert len(thirtythree_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-thirtythree", chapter_text("thirtythree", thirtythree_counts[1], thirtythree_marks,
                                                 cap_lines(thirtythree_counts[0], verdicts.CHAPTERS["thirtythree"])))


@pytest.mark.weektwo_shard("thirtysix-typical-b")
def test_day_thirty_sixs_visit_readout_is_reported(thirtysix_counts: Counts, thirtysix_marks: dict[str, str]):
    assert len(thirtysix_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-thirtysix", chapter_text("thirtysix", thirtysix_counts[1], thirtysix_marks,
                                               cap_lines(thirtysix_counts[0], verdicts.CHAPTERS["thirtysix"])))


@pytest.mark.weektwo_shard("thirtyseven-typical-b")
def test_day_thirty_sevens_visit_readout_is_reported(thirtyseven_counts: Counts, thirtyseven_marks: dict[str, str]):
    assert len(thirtyseven_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-thirtyseven", chapter_text("thirtyseven", thirtyseven_counts[1], thirtyseven_marks,
                                                 cap_lines(thirtyseven_counts[0], verdicts.CHAPTERS["thirtyseven"])))


@pytest.mark.weektwo_shard("thirtyeight-typical-b")
def test_day_thirty_eights_visit_readout_is_reported(thirtyeight_counts: Counts, thirtyeight_marks: dict[str, str]):
    assert len(thirtyeight_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-thirtyeight", chapter_text("thirtyeight", thirtyeight_counts[1], thirtyeight_marks,
                                                 cap_lines(thirtyeight_counts[0], verdicts.CHAPTERS["thirtyeight"])))


@pytest.mark.weektwo_shard("thirtynine-typical-b")
def test_day_thirty_nines_visit_readout_is_reported(thirtynine_counts: Counts, thirtynine_marks: dict[str, str]):
    assert len(thirtynine_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-thirtynine", chapter_text("thirtynine", thirtynine_counts[1], thirtynine_marks,
                                                cap_lines(thirtynine_counts[0], verdicts.CHAPTERS["thirtynine"])))


@pytest.mark.weektwo_shard("fortythree-typical-b")
def test_day_forty_threes_visit_readout_is_reported(fortythree_counts: Counts, fortythree_marks: dict[str, str]):
    assert len(fortythree_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-fortythree", chapter_text("fortythree", fortythree_counts[1], fortythree_marks,
                                                cap_lines(fortythree_counts[0], verdicts.CHAPTERS["fortythree"])))


@pytest.mark.weektwo_shard("fortyfour-typical-b")
def test_day_forty_fours_visit_readout_is_reported(fortyfour_counts: Counts, fortyfour_marks: dict[str, str]):
    assert len(fortyfour_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-fortyfour", chapter_text("fortyfour", fortyfour_counts[1], fortyfour_marks,
                                               cap_lines(fortyfour_counts[0], verdicts.CHAPTERS["fortyfour"])))


@pytest.mark.weektwo_shard("fortyfive-typical-b")
def test_day_forty_fives_visit_readout_is_reported(fortyfive_counts: Counts, fortyfive_marks: dict[str, str]):
    assert len(fortyfive_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-fortyfive", chapter_text("fortyfive", fortyfive_counts[1], fortyfive_marks,
                                               cap_lines(fortyfive_counts[0], verdicts.CHAPTERS["fortyfive"])))


@pytest.mark.weektwo_shard("fortysix-typical-b")
def test_day_forty_sixs_visit_readout_is_reported(fortysix_counts: Counts, fortysix_marks: dict[str, str]):
    assert len(fortysix_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-fortysix", chapter_text("fortysix", fortysix_counts[1], fortysix_marks,
                                              cap_lines(fortysix_counts[0], verdicts.CHAPTERS["fortysix"])))


@pytest.mark.weektwo_shard("fifty-typical-b")
def test_day_fiftys_visit_readout_is_reported(fifty_counts: Counts, fifty_marks: dict[str, str]):
    assert len(fifty_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-fifty", chapter_text("fifty", fifty_counts[1], fifty_marks,
                                           cap_lines(fifty_counts[0], verdicts.CHAPTERS["fifty"])))


@pytest.mark.weektwo_shard("fiftyone-typical-b")
def test_day_fifty_ones_visit_readout_is_reported(fiftyone_counts: Counts, fiftyone_marks: dict[str, str]):
    assert len(fiftyone_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-fiftyone", chapter_text("fiftyone", fiftyone_counts[1], fiftyone_marks,
                                              cap_lines(fiftyone_counts[0], verdicts.CHAPTERS["fiftyone"])))


@pytest.mark.weektwo_shard("fiftytwo-typical-b")
def test_day_fifty_twos_visit_readout_is_reported(fiftytwo_counts: Counts, fiftytwo_marks: dict[str, str]):
    assert len(fiftytwo_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-fiftytwo", chapter_text("fiftytwo", fiftytwo_counts[1], fiftytwo_marks,
                                              cap_lines(fiftytwo_counts[0], verdicts.CHAPTERS["fiftytwo"])))


@pytest.mark.weektwo_shard("fiftythree-typical-b")
def test_day_fifty_threes_visit_readout_is_reported(fiftythree_counts: Counts, fiftythree_marks: dict[str, str]):
    assert len(fiftythree_counts[1]) >= 3, "the chapter's visits were counted"
    rs.check("weektwo-fiftythree", chapter_text("fiftythree", fiftythree_counts[1], fiftythree_marks,
                                                cap_lines(fiftythree_counts[0], verdicts.CHAPTERS["fiftythree"])))
