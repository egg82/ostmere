"""`python -m tools.weektwo_shards --check` fails on a shard table that does not place each week-two test exactly once."""
import pytest
from pytest import CaptureFixture, MonkeyPatch

from tools import weektwo_shards as w


@pytest.fixture(scope="module")
def reads() -> dict[str, tuple[tuple[str, str] | None, str | None]]:
    return w.placed()


@pytest.mark.parametrize("fault,says", [
    ("", None),
    ("missing", "in no shard"),
    ("twice", "key held by more than one shard: nine"),
    ("stale", "shard selects no test: ghost"),
])
def test_the_check_passes_the_real_table_and_fails_each_planted_fault(
        reads: dict[str, tuple[tuple[str, str] | None, str | None]], monkeypatch: MonkeyPatch, capsys: CaptureFixture[str],
        fault: str, says: str | None):
    shards = dict(w.SHARDS)
    if fault == "missing":
        del shards["nine"]
    elif fault == "twice":
        shards["eleven"] = shards["eleven"] | {"nine"}
    elif fault == "stale":
        shards["ghost"] = frozenset({"ghost"})
    monkeypatch.setattr(w, "SHARDS", shards)
    code = w.check(reads)
    out = capsys.readouterr().out
    assert len(reads) > 100 and out.startswith("week two: ")
    assert code == (0 if says is None else 1), out
    assert says is None or says in out, out
