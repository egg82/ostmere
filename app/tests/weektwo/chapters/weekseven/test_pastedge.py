"""PastEdge (pastedge.py), on a stub play-on that tells a planted moment in the second slice: each slice's check sees
only its own ground, the planted moment lands in slice 2's, and slice 2 read alone is played on from slice 1's end, not
from the start. Ids only (CLAUDE.md, "Never spoil the owner")."""
from dataclasses import replace
from types import SimpleNamespace
from typing import cast

from ashfall_app.engine import Save, new_save
from tests.daythree.play.content import rules3
from tests.daytwo.play.player import DayTwoPlayer
from tests.weektwo.chapters.weekseven.pastedge import PastEdge
from tests.weektwo.chapters.weekseven.test_weektwo_fortyfour import PAST_EDGE_S, told, told_between

DAY_S = 24 * 3600


def test_a_moment_planted_in_the_second_slice_is_told_there_and_slice_two_alone_covers_slice_one():
    r = rules3()
    planted = next(i for i, t in enumerate(r.triggers) if t.id in told())
    start = new_save(r)
    stepped: list[tuple[int, int]] = []

    def step(s: Save, until: int) -> Save:
        stepped.append((s.time, until))
        fired = s.fired[:planted] + (True,) + s.fired[planted + 1:] if s.time < start.time + 1.5 * DAY_S <= until else s.fired
        return replace(s, time=until, fired=fired)

    edge = PastEdge(start, step, PAST_EDGE_S, 3)
    assert edge.end(2).time == start.time + 2 * DAY_S
    assert stepped == [(start.time, start.time + DAY_S), (start.time + DAY_S, start.time + 2 * DAY_S)]
    p = cast(DayTwoPlayer, SimpleNamespace(rules=r))
    found = [told_between(edge.end(k - 1), edge.end(k), p) for k in (1, 2, 3)]
    assert found == [set(), {str(r.triggers[planted].id)}, set()]
    assert len(stepped) == 3
