"""Golden saves (tests/saves/golden/f<FORMAT>/, written by tools/golden_saves.py; every format's are kept, so a FORMAT bump runs
the older ones through UPGRADES for real) load under today's opening and under a test change of it
(a new card a new trigger unlocks, a renamed store, a retuned work_s), keep everything they had earned under an id
both rules declare, drop the old store, and run on (engine design/savefile/saves-across-releases.txt, "Rebase", invariants 49 to 51).

Pushes advance each save one game day (the per-test ceiling, tests/conftest.py); the nightly tests-deep run sets
SAVES_DAYS=30."""
from functools import cache
import os
from pathlib import Path

import pytest

from ashfall_app.engine import (
    BP, FORMAT, OLDEST_FORMAT, AfterTime, IdKind, Order, Rules, Save, Step, StoreId, StoreValue, TriggerId, Unlock,
    UnlockKind, advance, rebase, rebase_logged,
)
from ashfall_app.rules.schema import to_rules
from tests.saves.changes import RETUNED, changed_opening
from tests.shipped_ruleset import ShippedRuleset

GOLDEN = Path(__file__).resolve().parent.parent / "golden"
SAVES = sorted(p for f in range(OLDEST_FORMAT, FORMAT + 1) for p in (GOLDEN / f"f{f}").glob("*.json"))
DAYS = int(os.environ.get("SAVES_DAYS", "1"))
DAY_S = 86_400
ROOTS = StoreId("roots")


@pytest.fixture(scope="module")
def todays(shipped_ruleset: ShippedRuleset) -> Rules:
    return shipped_ruleset.rs.rules


@cache
def changed_rules() -> Rules:
    return to_rules(changed_opening())


@pytest.fixture(scope="module")
def changed() -> Rules:
    """The change's Rules, built in setup: it re-parses and merges every content file, so it grows with each chapter and
    belongs to the fixture's own ceiling and not to the first test that reads it."""
    return changed_rules()


def text(path: Path) -> str:
    return path.read_text().strip()


def loaded(path: Path, rules: Rules) -> Save:
    """The golden save under today's opening: decoded if it is today's format and rules, else rebased."""
    return rebase(text(path), rules)


@pytest.fixture(scope="module")
def all_loaded(todays: Rules) -> dict[Path, Save]:
    """Every golden save under today's opening, built in setup so a test times only what it checks. Read-only."""
    return {p: loaded(p, todays) for p in SAVES}


def test_the_golden_saves_cover_the_opening_and_every_readable_format(all_loaded: dict[Path, Save]):
    assert all(any((GOLDEN / f"f{f}").glob("*.json")) for f in range(OLDEST_FORMAT, FORMAT + 1))
    assert len(SAVES) >= 10, SAVES
    saves = list(all_loaded.values())
    assert any(s.time == 0 for s in saves) and any(s.ended_at is not None for s in saves)
    assert any(s.mixes for s in saves) and any(s.orders for s in saves)
    assert any(ls.card is not None for s in saves for ls in s.lanes)


@pytest.fixture
def under_todays_opening(path: Path, todays: Rules) -> Save:
    return rebase_logged(text(path), todays).save


@pytest.mark.parametrize("path", SAVES, ids=lambda p: p.stem)
def test_a_golden_save_runs_on_under_todays_opening(path: Path, under_todays_opening: Save, todays: Rules):
    save = under_todays_opening
    advance(save, todays, save.time + DAYS * DAY_S)


@pytest.fixture
def under_the_change(path: Path, changed: Rules) -> Step:
    return rebase_logged(text(path), changed)


@pytest.mark.parametrize("path", SAVES, ids=lambda p: p.stem)
def test_a_golden_save_survives_a_content_change(path: Path, all_loaded: dict[Path, Save], under_the_change: Step,
                                                 todays: Rules, changed: Rules):
    before = all_loaded[path]
    step = under_the_change
    after = step.save
    _kept(before, after, todays, changed)
    today_dropped = dict(rebase_logged(text(path), todays).dropped)   # what the save's own rules had and today's lack
    assert dict(step.dropped) == {**today_dropped, IdKind.STORE: today_dropped.get(IdKind.STORE, 0) + 1}
    assert Unlock(UnlockKind.CARD, "gather_more") in after.unlocked
    assert after.fired[[t.id for t in changed.triggers].index(TriggerId("t_gather_more"))]
    assert changed.cards[0].lines[0] in [ln.key for ln in step.lines]
    assert all(ln.time == before.time for ln in step.lines)


@pytest.mark.parametrize("path", SAVES, ids=lambda p: p.stem)
def test_a_golden_save_runs_on_under_a_content_change(path: Path, under_the_change: Step, changed: Rules):
    after = under_the_change.save
    advance(after, changed, after.time + DAYS * DAY_S)


def _kept(before: Save, after: Save, todays: Rules, changed: Rules) -> None:
    """Invariants 49 and 51 for this change: nothing earned under an id both rules declare is taken back, the dropped
    store goes, and the retuned card's bar is rescaled."""
    assert after.time == before.time and after.ended_at == before.ended_at
    now = {st.store: st.segment.start_value for st in after.stores}
    assert ROOTS not in now
    for st in before.stores:
        if st.store != ROOTS:
            assert now[st.store] >= st.segment.start_value, st.store
    xp = {st.skill: st.xp.start_value for st in after.skills}
    assert all(xp[st.skill] >= st.xp.start_value for st in before.skills)
    work = {cs.card: cs for cs in after.cards}
    for cs in before.cards:
        w = cs.work.start_value
        if cs.card == RETUNED:
            n, rem = divmod(w, 45 * BP)
            w = n * 60 * BP + rem * 60 // 45
        assert (work[cs.card].work.start_value, work[cs.card].raised) == (w, cs.raised), cs.card
    assert {u for u in before.unlocked if u != Unlock(UnlockKind.STORE, ROOTS)} <= set(after.unlocked)
    fired = dict(zip((t.id for t in changed.triggers), after.fired))
    assert all(fired[t.id] for t, f in zip(todays.triggers, before.fired) if f)
    assert [m.id for m in after.mixes] == [m.id for m in before.mixes]
    assert after.orders == tuple(o for o in before.orders if ROOTS not in _stores(o))


def _stores(o: Order) -> set[StoreId]:
    return {c.subject.store for c in (o.when, *o.unless) if not isinstance(c, AfterTime) and isinstance(c.subject, StoreValue)}
