"""Which unseen line is a story moment (saves/story.py): a story line a wait line's countdown ends on, in the kept
catch-up, past the last write, of a catch-up that still fits its row."""
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import Connection, Engine

from ashfall_app.db import accounts as a
from ashfall_app.db import saves as s
from ashfall_app.db.engine import open_database
from ashfall_app.db.stored import ahead as kept_rows
from ashfall_app.saves.ahead import base_of
from ashfall_app.rules.goals import goal_defs
from ashfall_app.rules.schema import load_opening
from ashfall_app.saves.story import first_moment, moment_keys
from tests.shipped_ruleset import ShippedRuleset

T0 = datetime(2026, 11, 1, 12, tzinfo=UTC)
KEYS = frozenset({"told_a", "told_b"})
WRITTEN = s.Written(state="{}", format=1, rules_digest="d", decisions=1, game_time=1000, ended_at=None, build="b",
                    release=1, camp_level=0)


@pytest.fixture
def engine(pg_url: str) -> Iterator[Engine]:
    database = open_database(pg_url)
    yield database.engine
    database.close()


def kept(conn: Connection, lines: list[list[object]], base: str | None = None, game_time: int = 5000) -> tuple[int, int]:
    account = a.create_account(conn, T0)
    save = s.insert_save(conn, account, T0, WRITTEN)
    row = s.save(conn, save, account)
    assert row is not None
    assert kept_rows.keep(conn, kept_rows.AheadRecord(save, base or base_of(row), "d", 1, game_time, "{}", lines, []), T0)
    return save, account


def test_the_earliest_opening_line_past_the_last_write_is_the_moment(engine: Engine):
    with engine.begin() as conn:
        save, account = kept(conn, [[1500, 0, "plain", None], [3000, 1, "told_b", None], [2000, 2, "told_a", None]])
        assert first_moment(conn, save, account, KEYS) == T0 + timedelta(seconds=2000)


def test_a_catch_up_without_an_opening_line_has_no_moment(engine: Engine):
    with engine.begin() as conn:
        save, account = kept(conn, [[1500, 0, "plain", None], [1600, 1, "another", None]])
        assert first_moment(conn, save, account, KEYS) is None
        assert first_moment(conn, save, account, frozenset()) is None


def test_a_catch_up_that_no_longer_fits_its_row_says_nothing(engine: Engine):
    with engine.begin() as conn:
        save, account = kept(conn, [[2000, 0, "told_a", None]], base="not-the-row")
        assert first_moment(conn, save, account, KEYS) is None


def test_a_save_with_nothing_kept_has_no_moment(engine: Engine):
    with engine.begin() as conn:
        account = a.create_account(conn, T0)
        save = s.insert_save(conn, account, T0, WRITTEN)
        assert first_moment(conn, save, account, KEYS) is None


def test_the_shipped_countdowns_that_end_on_no_story_line_are_not_moments(shipped_ruleset: ShippedRuleset):
    o, rules = load_opening(), shipped_ruleset.rs.rules
    defs, found = goal_defs(o, rules), moment_keys(o, rules)
    clocks = [t for t in rules.triggers if (d := defs.get(str(t.id))) is not None and d.kind == "clock"]
    told = [t for t in clocks if found & {str(k) for k in t.outcome.lines}]
    silent = [t for t in clocks if not found & {str(k) for k in t.outcome.lines}]
    assert told and silent
    assert all(o.line_kinds[k] == "story" for k in found)
    assert not found & {str(k) for t in rules.triggers if str(t.id) not in defs for k in t.outcome.lines}
