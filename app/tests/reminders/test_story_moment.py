"""Which unseen landing is a story moment (saves/story.py): a clock-goal trigger, fired in the kept catch-up and not in
the save as written, whose outcome tells a line or unlocks something the player sees; and only for a catch-up that
still fits its row."""
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import Connection, Engine

from ashfall_app import engine as e
from ashfall_app.db import accounts as a
from ashfall_app.db import saves as s
from ashfall_app.db.engine import open_database
from ashfall_app.db.stored import ahead as kept_rows
from ashfall_app.rules.goals import goal_defs
from ashfall_app.saves.ahead import base_of
from ashfall_app.saves.interface import Ruleset
from ashfall_app.saves.story import first_moment, moment_triggers
from ashfall_app.saves.write import written
from tests.shipped_ruleset import ShippedRuleset

T0 = datetime(2026, 11, 1, 12, tzinfo=UTC)
REACHED = 5000


@pytest.fixture
def engine(pg_url: str) -> Iterator[Engine]:
    database = open_database(pg_url)
    yield database.engine
    database.close()


def clocks(shipped: ShippedRuleset) -> tuple[frozenset[int], frozenset[int]]:
    """(the moment triggers, the other clock-goal triggers) of the shipped rules, by position."""
    rules = shipped.rs.rules
    found = moment_triggers(shipped.opening, rules)
    defs = goal_defs(shipped.opening, rules)
    other = frozenset(i for i, t in enumerate(rules.triggers) if str(t.id) in defs and defs[str(t.id)].kind == "clock") - found
    return found, other


def kept(conn: Connection, rs: Ruleset, fired_before: frozenset[int], fired_after: frozenset[int],
         base: str | None = None) -> tuple[int, int]:
    """A save written fresh with `fired_before` fired, and a catch-up kept ahead of it with `fired_after` fired."""
    save = e.new_save(rs.rules)
    n = len(save.fired)
    before = replace(save, fired=tuple(i in fired_before for i in range(n)))
    after = replace(before, time=REACHED, fired=tuple(i in fired_after for i in range(n)))
    account = a.create_account(conn, T0)
    sid = s.insert_save(conn, account, T0, written(before, 1, rs))
    row = s.save(conn, sid, account)
    assert row is not None
    assert kept_rows.keep(conn, kept_rows.AheadRecord(sid, base or base_of(row), rs.digest, rs.release, REACHED,
                                                      e.encode(after, rs.rules), [], []), T0)
    return sid, account


def test_a_moment_trigger_fired_in_the_catch_up_is_found_when_it_was_reached(engine: Engine,
                                                                            shipped_ruleset: ShippedRuleset):
    found, _ = clocks(shipped_ruleset)
    rs, one = shipped_ruleset.rs, min(found)
    with engine.begin() as conn:
        sid, account = kept(conn, rs, frozenset(), frozenset({one}))
        assert first_moment(conn, sid, account, rs, found) == T0 + timedelta(seconds=REACHED)


def test_a_countdown_that_brings_nothing_to_see_or_read_is_not_a_moment(engine: Engine, shipped_ruleset: ShippedRuleset):
    found, other = clocks(shipped_ruleset)
    rs = shipped_ruleset.rs
    with engine.begin() as conn:
        sid, account = kept(conn, rs, frozenset(), frozenset(other))
        assert other and first_moment(conn, sid, account, rs, found) is None


def test_one_fired_before_the_last_write_was_seen(engine: Engine, shipped_ruleset: ShippedRuleset):
    found, _ = clocks(shipped_ruleset)
    rs, one = shipped_ruleset.rs, min(found)
    with engine.begin() as conn:
        sid, account = kept(conn, rs, frozenset({one}), frozenset({one}))
        assert first_moment(conn, sid, account, rs, found) is None


def test_a_catch_up_that_no_longer_fits_its_row_says_nothing(engine: Engine, shipped_ruleset: ShippedRuleset):
    found, _ = clocks(shipped_ruleset)
    rs = shipped_ruleset.rs
    with engine.begin() as conn:
        sid, account = kept(conn, rs, frozenset(), frozenset({min(found)}), base="not-the-row")
        assert first_moment(conn, sid, account, rs, found) is None


def test_a_save_with_nothing_kept_has_no_moment(engine: Engine, shipped_ruleset: ShippedRuleset):
    found, _ = clocks(shipped_ruleset)
    rs = shipped_ruleset.rs
    with engine.begin() as conn:
        account = a.create_account(conn, T0)
        sid = s.insert_save(conn, account, T0, written(e.new_save(rs.rules), 1, rs))
        assert first_moment(conn, sid, account, rs, found) is None


def test_the_shipped_moment_triggers_all_show_something_and_some_countdowns_do_not(shipped_ruleset: ShippedRuleset):
    found, other = clocks(shipped_ruleset)
    triggers = shipped_ruleset.rs.rules.triggers
    assert found and other
    assert all(triggers[i].outcome.lines or triggers[i].outcome.unlocks for i in found)
    assert not any(triggers[i].outcome.lines for i in other)
