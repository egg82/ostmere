"""A join once the new game is released (ashfall_app.RELEASED): the old saves never stop it or raise a question, and a new
game is neither lost nor moved without an answer. Through the app on a database of the test's own (devices.py)."""
from collections.abc import Iterator
from dataclasses import replace

import pytest

import ashfall_app
from ashfall_app import logs
from ashfall_app.api.player import save_routes
from ashfall_app.saves.towns.service import PgTowns
from tests.accounts.devices import JOIN_KEY, Browser, Site, code_of, site
from tests.accounts.test_devices_merge import games
from tests.saves.towns.conftest import GAME


@pytest.fixture
def s(pg_url: str, monkeypatch: pytest.MonkeyPatch) -> Iterator[Site]:
    with site(pg_url, monkeypatch) as found:
        monkeypatch.setattr(ashfall_app, "RELEASED", True)
        towns = PgTowns(found.app.state.db.engine, GAME, found.clock, stop_for=lambda: lambda: False, seed=lambda: 7)
        found.app.state.services = replace(found.app.state.services, towns=towns)
        yield found


def game(b: Browser) -> int:
    """A new game begun on this browser, with one line in its journal; its account."""
    r = b.http.post("/api/town", json={"second_of_day": 0})
    assert r.status_code == 200, r.text
    account: int = b.site.scalar("SELECT account_id FROM towns ORDER BY started_at DESC, account_id DESC LIMIT 1")
    b.site.run("INSERT INTO town_said (account_id, day, line) VALUES (:a, 1, 'x')", a=account)
    return account


def held(s: Site) -> tuple[object, object, object]:
    """Whose each new game, journal line and old save is."""
    return (s.scalar("SELECT string_agg(account_id::text, ',' ORDER BY account_id) FROM towns"),
            s.scalar("SELECT string_agg(account_id::text, ',' ORDER BY id) FROM town_said"),
            s.scalar("SELECT string_agg(id || ':' || account_id, ',' ORDER BY id) FROM saves"))


def counts(s: Site) -> tuple[int, int, int]:
    return (s.scalar("SELECT count(*) FROM towns"), s.scalar("SELECT count(*) FROM town_said"),
            s.scalar("SELECT count(*) FROM saves"))


def test_old_saves_past_the_cap_never_stop_a_join_and_all_arrive(s: Site):
    a, b = Browser(s), Browser(s)
    there, here = games(a, 3), games(b, 4)
    r = b.join(code_of(a.code()))
    assert r.status_code == 200, r.text
    assert r.json()["moved"] == 4
    assert sorted(x["save_id"] for x in b.me()["saves"]) == sorted(there + here)


def test_a_game_here_and_none_there_is_always_asked_about_then_taken_along_with_its_journal(s: Site):
    a, b = Browser(s), Browser(s)
    a.begin()
    here = game(b)   # begun and not yet played
    code, before = code_of(a.code()), held(s)
    r = b.join(code)
    assert r.status_code == 409 and r.json()["code"] == "confirm_merge", r.text
    assert r.json()["merge"]["words_replaced"] is False and held(s) == before
    assert b.join(code, merge=True).status_code == 200
    there = s.scalar("SELECT account_id FROM towns")
    assert there != here and counts(s)[:2] == (1, 1)
    assert s.scalar("SELECT account_id FROM town_said") == there


def test_the_question_says_when_this_devices_words_will_stop(s: Site):
    a, b = Browser(s), Browser(s)
    a.begin()
    game(b)
    assert b.words().status_code == 200
    said = a.words().json()["words"]
    r = b.join(said)
    assert r.json()["code"] == "confirm_merge" and r.json()["merge"]["words_replaced"] is True


def test_old_saves_and_a_game_with_none_there_are_asked_about_and_never_called_full(s: Site):
    a, b = Browser(s), Browser(s)
    games(a, 3)
    games(b, 3)
    game(b)
    code = code_of(a.code())
    assert b.join(code).json()["code"] == "confirm_merge"
    assert b.join(code, merge=True).status_code == 200
    assert len(b.me()["saves"]) == 6 and counts(s)[:2] == (1, 1)


def test_two_games_are_refused_and_going_over_leaves_this_one_behind_with_new_words(s: Site):
    a, b = Browser(s), Browser(s)
    game(a)
    here = game(b)
    code, before = code_of(a.code()), held(s)
    for merge in (False, True):
        r = b.join(code, merge=merge)
        assert r.status_code == 409 and r.json()["code"] == "too_many_saves", r.text
        assert held(s) == before
    r = b.join(code, keep=True)
    assert r.status_code == 200, r.text
    words = r.json()["kept"]["words"]
    assert len(words.split("-")) == 4 and held(s) == before
    back = Browser(s)
    assert back.join(words).status_code == 200
    assert s.scalar("SELECT count(*) FROM sessions WHERE account_id = :d", d=here) == 1


def test_going_over_from_a_game_with_words_makes_none(s: Site):
    a, b = Browser(s), Browser(s)
    game(a)
    game(b)
    said = b.words().json()["words"]
    r = b.join(code_of(a.code()), keep=True)
    assert r.json()["kept"]["words"] is None, r.text
    assert Browser(s).join(said).status_code == 200


@pytest.mark.parametrize("there_has_a_game", [False, True])
@pytest.mark.parametrize("old_saves", [0, 3])
def test_no_game_is_moved_without_an_answer(s: Site, there_has_a_game: bool, old_saves: int):
    a, b = Browser(s), Browser(s)
    games(a, 3)
    games(b, old_saves)
    if there_has_a_game:
        game(a)
    game(b)
    code, before = code_of(a.code()), held(s)
    assert b.join(code).status_code == 409
    assert held(s) == before


@pytest.mark.parametrize("keep", [False, True])
@pytest.mark.parametrize("there_has_a_game", [False, True])
def test_no_game_is_lost_by_a_join(s: Site, there_has_a_game: bool, keep: bool):
    a, b = Browser(s), Browser(s)
    games(a, 3)
    games(b, 3)
    if there_has_a_game:
        game(a)
    game(b)
    code, before = code_of(a.code()), counts(s)
    for merge in (False, True):
        b.join(code, merge=merge, keep=keep and merge)
    assert counts(s) == before
    assert s.scalar("SELECT count(*) FROM town_said s LEFT JOIN towns t USING (account_id) WHERE t.account_id IS NULL") == 0


def test_the_old_game_is_no_longer_played_and_its_saves_stay_as_they_are(s: Site, monkeypatch: pytest.MonkeyPatch):
    a = Browser(s)
    save_id = a.play()
    kept = "SELECT (SELECT string_agg(s::text, '|') FROM saves s) || (SELECT count(*) FROM accounts)"
    before = s.scalar(kept)
    s.clock.tick(3600)
    monkeypatch.setattr(save_routes, "RELEASED", True)
    for path in ("open", "advance", "forecast", "decisions"):
        r = a.http.post(f"/api/saves/{save_id}/{path}")
        assert (r.status_code, r.json()["code"]) == (404, "not_found"), path   # the old page reloads on this code alone
    for who in (a, Browser(s)):
        r = who.http.post("/api/saves")
        assert (r.status_code, r.json()["code"]) == (404, "not_found")
    assert s.scalar(kept) == before


def test_no_log_line_holds_a_code_words_a_hash_a_token_or_the_address(s: Site, capsys: pytest.CaptureFixture[str]):
    logs.setup()
    capsys.readouterr()
    a, b = Browser(s, "203.0.113.41"), Browser(s, "203.0.113.42")
    a.play()
    code = code_of(a.code())
    said = a.words().json()["words"]
    game(b)
    assert b.join(code).status_code == 409
    assert b.join(said).status_code == 409
    assert Browser(s, "203.0.113.43").join(code).status_code == 200
    assert Browser(s, "203.0.113.44").join(said.upper()).status_code == 200
    assert Browser(s, "203.0.113.45").join(code).status_code == 404
    assert Browser(s, "203.0.113.46").join("zebra-zebra-zebra-zebra").status_code == 404
    out = capsys.readouterr().out
    assert "event=join.ok" in out and "event=transfer.made" in out and "event=words.made" in out, "blind: no lines"
    assert "reason=confirm_needed" in out and "reason=no_such_code" in out
    with s.db.connect() as c:
        hashes = [bytes(v) for (v,) in c.exec_driver_sql(
            "SELECT code_hash FROM transfer_codes UNION ALL SELECT words_hash FROM accounts WHERE words_hash IS NOT"
            " NULL UNION ALL SELECT token_hash FROM sessions UNION ALL SELECT who FROM tries")]
    assert len([h for h in hashes if len(h) >= 32]) >= 4, "too few hashes read: the probe saw nothing"
    planted = [code, code.replace("-", ""), said, said.upper(), "zebra", a.session() or "?", b.session() or "?",
               "203.0.113.4", JOIN_KEY.hex()]
    planted += [h.hex() for h in hashes if len(h) >= 32] + [h[3:].hex() for h in hashes if len(h) >= 32]
    for i, secret in enumerate(planted):
        assert secret not in out, f"a log line holds planted secret #{i}"
