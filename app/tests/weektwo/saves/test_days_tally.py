"""The calendar days a chapter carries from the saved end it played on from (verdicts.chapter_days) are the days a count of its whole
play gives: day nine's plays, each counted on from day eight's saved days (the file chapter_saves wrote, where the saves
are present, else counted at that end the way it writes them) and counted from the start, agree day by day. The
control shows the comparison sees one wrong carried day."""
from collections import Counter

import pytest

from tests.daytwo.conftest import PLAY_TIMEOUT_S
from tests.daytwo.play.player import DayTwoPlayer
from tests.dayone.absence import daily
from tests.weektwo import ends, verdicts
from tests.weektwo.routes import NINE_PUSH_ROUTES, saved_end

pytestmark = [pytest.mark.playthrough, pytest.mark.timeout(PLAY_TIMEOUT_S)]


@pytest.mark.parametrize("nine_route", NINE_PUSH_ROUTES, indirect=True)
def test_a_chapters_days_counted_on_from_the_saved_days_equal_its_whole_count(nine_route: tuple[str, DayTwoPlayer]):
    name, p = nine_route
    have = ends.saved_days("eight", name) or verdicts.days_at_end("week1", name, saved_end("eight", name))
    whole = daily.whole_days(p, p.visits[-1].end)
    assert len(have) > verdicts.WEEK_ONE_DAYS and whole > len(have), (name, len(have), whole)
    full = verdicts.counted_days(p, whole, [])
    assert verdicts.counted_days(p, whole, have) == full, name
    assert verdicts.chapter_days("nine", name, p) == full[verdicts.WEEK_ONE_DAYS:], name
    wrong = [*have[:-1], have[-1] + Counter({"line": 1})]
    assert verdicts.counted_days(p, whole, wrong) != full, "the comparison sees a wrong carried day"
