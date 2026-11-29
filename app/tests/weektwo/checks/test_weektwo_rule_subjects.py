"""Every subject the page has shown in a chapter of week two and days fifteen to fifty-three is one the full condition editor offers
(tests/rule_subjects.py; week one's own is test_weekone_rule_subjects.py). Each chapter's typical play is read from
the save it starts on, so a chapter costs its own play alone. Ids only (CLAUDE.md, "Never spoil the owner")."""
import pytest

from ashfall_app.api.world import content_models as cm
from ashfall_app.api import models as w
from tests.daytwo.conftest import PLAY_TIMEOUT_S
from tests.daytwo.play.player import DayTwoPlayer
from tests import rule_subjects
from tests.weektwo.routes import start

pytestmark = [pytest.mark.playthrough, pytest.mark.timeout(PLAY_TIMEOUT_S)]
Route = tuple[str, DayTwoPlayer]
TYPICAL = ["typical"]


def chapter_views(chapter: str, route: Route) -> list[w.View]:
    """The wire Views of the chapter's own saves: from the last save of the play it starts on."""
    name, p = route
    begun = len(start(chapter, name, 0).history)
    assert 0 < begun < len(p.history), f"{chapter}: no saves of its own"
    return rule_subjects.wire(p.history[begun - 1:])


@pytest.fixture(scope="session")
def content() -> cm.Content:
    return rule_subjects.content()


@pytest.fixture(scope="session")
def eight_views(eight_route: Route) -> list[w.View]:
    return chapter_views("eight", eight_route)


@pytest.fixture(scope="session")
def nine_views(nine_route: Route) -> list[w.View]:
    return chapter_views("nine", nine_route)


@pytest.fixture(scope="session")
def eleven_views(eleven_route: Route) -> list[w.View]:
    return chapter_views("eleven", eleven_route)


@pytest.fixture(scope="session")
def twelve_views(twelve_route: Route) -> list[w.View]:
    return chapter_views("twelve", twelve_route)


@pytest.fixture(scope="session")
def fifteen_views(fifteen_route: Route) -> list[w.View]:
    return chapter_views("fifteen", fifteen_route)


@pytest.fixture(scope="session")
def sixteen_views(sixteen_route: Route) -> list[w.View]:
    return chapter_views("sixteen", sixteen_route)


@pytest.fixture(scope="session")
def eighteen_views(eighteen_route: Route) -> list[w.View]:
    return chapter_views("eighteen", eighteen_route)


@pytest.fixture(scope="session")
def nineteen_views(nineteen_route: Route) -> list[w.View]:
    return chapter_views("nineteen", nineteen_route)


@pytest.fixture(scope="session")
def twentytwo_views(twentytwo_route: Route) -> list[w.View]:
    return chapter_views("twentytwo", twentytwo_route)


@pytest.fixture(scope="session")
def twentythree_views(twentythree_route: Route) -> list[w.View]:
    return chapter_views("twentythree", twentythree_route)


@pytest.fixture(scope="session")
def twentyfive_views(twentyfive_route: Route) -> list[w.View]:
    return chapter_views("twentyfive", twentyfive_route)


@pytest.fixture(scope="session")
def twentyseven_views(twentyseven_route: Route) -> list[w.View]:
    return chapter_views("twentyseven", twentyseven_route)


@pytest.fixture(scope="session")
def twentynine_views(twentynine_route: Route) -> list[w.View]:
    return chapter_views("twentynine", twentynine_route)


@pytest.fixture(scope="session")
def thirty_views(thirty_route: Route) -> list[w.View]:
    return chapter_views("thirty", thirty_route)


@pytest.fixture(scope="session")
def thirtyone_views(thirtyone_route: Route) -> list[w.View]:
    return chapter_views("thirtyone", thirtyone_route)


@pytest.fixture(scope="session")
def thirtythree_views(thirtythree_route: Route) -> list[w.View]:
    return chapter_views("thirtythree", thirtythree_route)


@pytest.fixture(scope="session")
def thirtysix_views(thirtysix_route: Route) -> list[w.View]:
    return chapter_views("thirtysix", thirtysix_route)


@pytest.fixture(scope="session")
def thirtyseven_views(thirtyseven_route: Route) -> list[w.View]:
    return chapter_views("thirtyseven", thirtyseven_route)


@pytest.fixture(scope="session")
def thirtyeight_views(thirtyeight_route: Route) -> list[w.View]:
    return chapter_views("thirtyeight", thirtyeight_route)


@pytest.fixture(scope="session")
def thirtynine_views(thirtynine_route: Route) -> list[w.View]:
    return chapter_views("thirtynine", thirtynine_route)


@pytest.fixture(scope="session")
def fortythree_views(fortythree_route: Route) -> list[w.View]:
    return chapter_views("fortythree", fortythree_route)


@pytest.mark.parametrize("eight_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_eight_is_offered(content: cm.Content, eight_views: list[w.View]):
    assert rule_subjects.unoffered(content, eight_views) == []


@pytest.mark.parametrize("nine_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_nine_is_offered(content: cm.Content, nine_views: list[w.View]):
    assert rule_subjects.unoffered(content, nine_views) == []


@pytest.mark.parametrize("eleven_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_eleven_is_offered(content: cm.Content, eleven_views: list[w.View]):
    assert rule_subjects.unoffered(content, eleven_views) == []


@pytest.mark.parametrize("twelve_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_twelve_is_offered(content: cm.Content, twelve_views: list[w.View]):
    assert rule_subjects.unoffered(content, twelve_views) == []


@pytest.mark.parametrize("fifteen_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_fifteen_is_offered(content: cm.Content, fifteen_views: list[w.View]):
    assert rule_subjects.unoffered(content, fifteen_views) == []


@pytest.mark.parametrize("sixteen_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_sixteen_is_offered(content: cm.Content, sixteen_views: list[w.View]):
    assert rule_subjects.unoffered(content, sixteen_views) == []


@pytest.mark.parametrize("eighteen_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_eighteen_is_offered(content: cm.Content, eighteen_views: list[w.View]):
    assert rule_subjects.unoffered(content, eighteen_views) == []


@pytest.mark.parametrize("nineteen_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_nineteen_is_offered(content: cm.Content, nineteen_views: list[w.View]):
    assert rule_subjects.unoffered(content, nineteen_views) == []


@pytest.mark.parametrize("twentytwo_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_twenty_two_is_offered(content: cm.Content, twentytwo_views: list[w.View]):
    assert rule_subjects.unoffered(content, twentytwo_views) == []


@pytest.mark.parametrize("twentythree_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_twenty_three_is_offered(content: cm.Content, twentythree_views: list[w.View]):
    assert rule_subjects.unoffered(content, twentythree_views) == []


@pytest.mark.parametrize("twentyfive_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_twenty_five_is_offered(content: cm.Content, twentyfive_views: list[w.View]):
    assert rule_subjects.unoffered(content, twentyfive_views) == []


@pytest.mark.parametrize("twentyseven_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_twenty_seven_is_offered(content: cm.Content, twentyseven_views: list[w.View]):
    assert rule_subjects.unoffered(content, twentyseven_views) == []


@pytest.mark.parametrize("twentynine_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_twenty_nine_is_offered(content: cm.Content, twentynine_views: list[w.View]):
    assert rule_subjects.unoffered(content, twentynine_views) == []


@pytest.mark.parametrize("thirty_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_thirty_is_offered(content: cm.Content, thirty_views: list[w.View]):
    assert rule_subjects.unoffered(content, thirty_views) == []


@pytest.mark.parametrize("thirtyone_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_thirty_one_is_offered(content: cm.Content, thirtyone_views: list[w.View]):
    assert rule_subjects.unoffered(content, thirtyone_views) == []


@pytest.mark.parametrize("thirtythree_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_thirty_three_is_offered(content: cm.Content, thirtythree_views: list[w.View]):
    assert rule_subjects.unoffered(content, thirtythree_views) == []


@pytest.mark.parametrize("thirtysix_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_thirty_six_is_offered(content: cm.Content, thirtysix_views: list[w.View]):
    assert rule_subjects.unoffered(content, thirtysix_views) == []


@pytest.mark.parametrize("thirtyseven_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_thirty_seven_is_offered(content: cm.Content, thirtyseven_views: list[w.View]):
    assert rule_subjects.unoffered(content, thirtyseven_views) == []


@pytest.mark.parametrize("thirtyeight_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_thirty_eight_is_offered(content: cm.Content, thirtyeight_views: list[w.View]):
    assert rule_subjects.unoffered(content, thirtyeight_views) == []


@pytest.mark.parametrize("thirtynine_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_thirty_nine_is_offered(content: cm.Content, thirtynine_views: list[w.View]):
    assert rule_subjects.unoffered(content, thirtynine_views) == []


@pytest.mark.parametrize("fortythree_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_forty_three_is_offered(content: cm.Content, fortythree_views: list[w.View]):
    assert rule_subjects.unoffered(content, fortythree_views) == []


@pytest.fixture(scope="session")
def fortyfour_views(fortyfour_route: Route) -> list[w.View]:
    return chapter_views("fortyfour", fortyfour_route)


@pytest.mark.parametrize("fortyfour_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_forty_four_is_offered(content: cm.Content, fortyfour_views: list[w.View]):
    assert rule_subjects.unoffered(content, fortyfour_views) == []


@pytest.fixture(scope="session")
def fortyfive_views(fortyfive_route: Route) -> list[w.View]:
    return chapter_views("fortyfive", fortyfive_route)


@pytest.mark.parametrize("fortyfive_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_forty_five_is_offered(content: cm.Content, fortyfive_views: list[w.View]):
    assert rule_subjects.unoffered(content, fortyfive_views) == []


@pytest.fixture(scope="session")
def fortysix_views(fortysix_route: Route) -> list[w.View]:
    return chapter_views("fortysix", fortysix_route)


@pytest.mark.parametrize("fortysix_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_forty_six_is_offered(content: cm.Content, fortysix_views: list[w.View]):
    assert rule_subjects.unoffered(content, fortysix_views) == []


@pytest.fixture(scope="session")
def fifty_views(fifty_route: Route) -> list[w.View]:
    return chapter_views("fifty", fifty_route)


@pytest.mark.parametrize("fifty_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_fifty_is_offered(content: cm.Content, fifty_views: list[w.View]):
    assert rule_subjects.unoffered(content, fifty_views) == []


@pytest.fixture(scope="session")
def fiftyone_views(fiftyone_route: Route) -> list[w.View]:
    return chapter_views("fiftyone", fiftyone_route)


@pytest.mark.parametrize("fiftyone_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_fifty_one_is_offered(content: cm.Content, fiftyone_views: list[w.View]):
    assert rule_subjects.unoffered(content, fiftyone_views) == []


@pytest.fixture(scope="session")
def fiftytwo_views(fiftytwo_route: Route) -> list[w.View]:
    return chapter_views("fiftytwo", fiftytwo_route)


@pytest.mark.parametrize("fiftytwo_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_fifty_two_is_offered(content: cm.Content, fiftytwo_views: list[w.View]):
    assert rule_subjects.unoffered(content, fiftytwo_views) == []


@pytest.fixture(scope="session")
def fiftythree_views(fiftythree_route: Route) -> list[w.View]:
    return chapter_views("fiftythree", fiftythree_route)


@pytest.mark.parametrize("fiftythree_route", TYPICAL, indirect=True)
def test_every_subject_shown_on_day_fifty_three_is_offered(content: cm.Content, fiftythree_views: list[w.View]):
    assert rule_subjects.unoffered(content, fiftythree_views) == []
