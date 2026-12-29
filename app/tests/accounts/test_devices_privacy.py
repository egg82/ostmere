"""What moving to another device keeps out of the logs, and how it behaves under two redeems at once and a write from
another site; and that the build before migration 0004 still writes its rows on the new schema."""
import threading
from collections.abc import Iterator

import psycopg
import pytest

from tests.accounts.devices import SITE, Browser, Site, code_of, site


@pytest.fixture
def s(pg_url: str, monkeypatch: pytest.MonkeyPatch) -> Iterator[Site]:
    with site(pg_url, monkeypatch) as found:
        yield found


def test_two_redeems_of_one_code_at_once_join_one_browser(s: Site):
    a = Browser(s)
    a.play()
    code = code_of(a.code())
    browsers = [Browser(s) for _ in range(6)]
    got: list[int] = []
    def redeem(b: Browser) -> None:
        got.append(b.join(code).status_code)

    threads = [threading.Thread(target=redeem, args=(b,)) for b in browsers]
    for th in threads:
        th.start()
    for th in threads:
        th.join(10)
    assert sorted(got) == [200] + [404] * 5


def test_a_write_from_another_site_is_refused_and_not_cached(s: Site):
    a = Browser(s)
    a.begin()
    for path, body in (("/api/me/transfer-code", None), ("/api/me/words", None), ("/api/join", {"typed": "x"})):
        r = a.http.post(path, json=body, headers={"Origin": "https://evil.example"})
        assert r.status_code == 403 and r.json()["code"] == "cross_site" and r.headers["cache-control"] == "no-store"
        r = a.http.post(path, content=b"typed=x", headers={"Origin": SITE, "Content-Type": "text/plain"})
        assert r.status_code == 415 and r.json()["code"] == "not_json"
    assert s.scalar("SELECT count(*) FROM transfer_codes") == 0


def test_the_build_before_0004_writes_its_rows_on_the_new_schema(pg_url: str):
    """Expand only: the inserts the previous build makes (no words, no codes) still go in."""
    with psycopg.connect(pg_url) as c:
        acc = c.execute("INSERT INTO accounts (created_at, last_seen_at) VALUES (now(), now()) RETURNING id").fetchone()
        assert acc is not None
        c.execute("INSERT INTO sessions (account_id, token_hash, created_at, last_seen_at) VALUES (%s, 'x', now(),"
                  " now())", (acc[0],))
        row = c.execute("SELECT words_hash, words_made_at, presentation FROM accounts").fetchone()
    assert row == (None, None, {})
