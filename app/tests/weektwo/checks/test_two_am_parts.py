"""A chapter's 2 AM replay in parts (verdicts.two_am_part) plays each part once, however its callers spell the arguments:
the conftest's part fixtures ask for (chapter, k), the babysitter's check for (chapter, last, seed), and each part goes on
from the one before. When part k-1 was cached under the other spelling, every part from the second on and the check
replayed the part before it again, doubling a long chapter's shard. Played on a stand-in chapter, with the pair faked."""
from types import SimpleNamespace as NS

import pytest

from ashfall_app.engine import CardId, TapCard
from tests.weektwo import verdicts

PARTS = 3


@pytest.fixture
def played(monkeypatch: pytest.MonkeyPatch) -> list[tuple[int, object]]:
    """The (until, resumed) of each pair played for a stand-in chapter of PARTS parts."""
    calls: list[tuple[int, object]] = []

    def pair(rules: object, s0: object, log: object, until: int, present: object, boosts: object,
             resumed: object) -> tuple[object, object]:
        calls.append((until, resumed))
        return NS(save=NS(time=until)), NS(save=NS(time=until))

    w = NS(visits=[NS(start=0, end=10), NS(start=20, end=30)], history=[(NS(time=10), None)],
           decisions=[(25, None, TapCard(CardId("x")))], landed_at={"B": 100}, stop_beat=lambda: "B", rules=None)
    def play(route: str, seed: int = 0) -> NS:
        return w

    def span(p: object, later: object) -> tuple[int, int]:
        return 2, 2

    monkeypatch.setattr(verdicts, "PLAYS", {"stand": play})
    monkeypatch.setattr(verdicts, "CHAPTERS", {"stand": NS(queued=())})
    monkeypatch.setattr(verdicts, "TWO_AM_PARTS", {"stand": PARTS})
    monkeypatch.setattr(verdicts.v1, "span", span)
    monkeypatch.setattr(verdicts, "replay_pair", pair)
    monkeypatch.setattr(verdicts, "_pairs", {})
    return calls


def test_each_part_and_the_check_play_each_part_once(played: list[tuple[int, object]]):
    parts = [verdicts.two_am_part("stand", k) for k in range(PARTS - 1)]
    whole = verdicts.two_am(0, "stand")
    assert len(played) == PARTS, f"{len(played)} pairs played for {PARTS} parts"
    assert [resumed for _, resumed in played] == [None, *parts]
    assert whole[0].save.time == played[-1][0] == 100 + verdicts.AFTER_END_S, "the last part is the replay whole"
