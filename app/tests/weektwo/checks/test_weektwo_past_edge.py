"""Past the edge of written content nothing tells another moment (docs/design/weeks/week-seven-plan.md, item 12): typical's
play through the last chapter (chapter_checks.EDGE), played on PAST_EDGE_S with nobody deciding, fires no trigger with a
story line, so the end card is the last thing written. One slice of the span a test, in the edge chapter's shard of its
own (chapter_checks.EDGE_C), which moves to each new last chapter with the check. Ids only (CLAUDE.md, "Never spoil the
owner")."""
import pytest

from ashfall_app.engine import advance
from tests.daytwo.conftest import PLAY_TIMEOUT_S
from tests.daytwo.play.player import DayTwoPlayer
from tests.weekone import verdicts as v1
from tests.weektwo import keys, verdicts
from tests.weektwo.checks import chapter_checks
from tests.weektwo.checks.chapter_checks import EDGE, EDGE_C
from tests.weektwo.checks.pastedge import EDGE_SLICES, PAST_EDGE_S, PastEdge, told_between

pytestmark = [pytest.mark.playthrough, pytest.mark.timeout(PLAY_TIMEOUT_S)]
_edges: dict[int, tuple[DayTwoPlayer, PastEdge]] = {}


def past_edge(p: DayTwoPlayer) -> PastEdge:
    """`p`'s last save played on PAST_EDGE_S with nobody deciding, in EDGE_SLICES slices the slice tests of one play share."""
    if id(p) not in _edges:
        _edges[id(p)] = (p, PastEdge(p.save, lambda s, t: advance(s, p.rules, t), PAST_EDGE_S, EDGE_SLICES))
    return _edges[id(p)][1]


@pytest.mark.weektwo_shard(EDGE_C)
@pytest.mark.parametrize("edge_slice", range(1, EDGE_SLICES + 1))
@pytest.mark.parametrize("edge_route", ["typical"], indirect=True)
def test_nothing_past_the_edge_tells_another_moment(edge_route: tuple[str, DayTwoPlayer], edge_slice: int):
    """The control, read from the route's own play with no second play-on: between the end of the chapter before and the
    edge chapter's end the same reading tells the edge chapter's moments (its row's `edge_told`)."""
    _, p = edge_route
    edge = past_edge(p)
    assert told_between(edge.end(edge_slice - 1), edge.end(edge_slice), p.rules) == set(), edge_slice
    before = verdicts.CHAPTERS[str(keys.before(EDGE))]
    control = set(chapter_checks.row(EDGE)["edge_told"])
    assert control and control <= told_between(v1.exit_save(p, before), p.save, p.rules)
