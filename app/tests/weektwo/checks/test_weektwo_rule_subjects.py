"""Every subject the page has shown in a chapter after week one (routes.CHAPTERS) is one the full condition editor offers
(tests/rule_subjects.py; week one's own is test_weekone_rule_subjects.py). Each chapter's typical play is read from
the save it starts on, so a chapter costs its own play alone. Ids only (CLAUDE.md, "Never spoil the owner")."""
import pytest

from ashfall_app.api.world import content_models as cm
from ashfall_app.api import models as w
from tests.daytwo.conftest import PLAY_TIMEOUT_S
from tests.daytwo.play.player import DayTwoPlayer
from tests import rule_subjects
from tests.weektwo.routes import CHAPTERS, start

pytestmark = [pytest.mark.playthrough, pytest.mark.timeout(PLAY_TIMEOUT_S)]
Route = tuple[str, DayTwoPlayer]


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
def views(request: pytest.FixtureRequest, chapter_play: Route) -> list[w.View]:
    """The chapter's (request.param) typical play's own wire Views, read in setup."""
    return chapter_views(request.param, chapter_play)


@pytest.mark.parametrize("chapter_play, views", [pytest.param((c, "typical"), c, id=c) for c in CHAPTERS], indirect=True)
def test_every_subject_shown_in_a_chapter_is_offered(content: cm.Content, views: list[w.View]):
    assert rule_subjects.unoffered(content, views) == []
