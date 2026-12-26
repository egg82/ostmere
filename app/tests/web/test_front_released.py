"""The front page on both sides of the release (ashfall_app.RELEASED). Until then "/" is the old game's and the new one is at
/new. After it "/" is the same page loading the bundle that leads into the new game, which is at /play, and /new leads to "/"."""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import ashfall_app
from ashfall_app.web import app as web
from tests.web.test_web import page_files

__all__ = ["page_files"]


@pytest.fixture
def client(page_files: Path, monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest) -> TestClient:
    monkeypatch.setattr(ashfall_app, "RELEASED", request.param)
    return TestClient(web.create_app(), follow_redirects=False)


@pytest.mark.parametrize("client", [False], indirect=True)
def test_until_the_release_the_front_page_is_the_old_games_and_the_new_one_is_at_new(client: TestClient):
    front = client.get("/").text
    assert '"/build/main-abc-1/game.js"' in front and '"/build/main-abc-1/game.css"' in front and "/main-abc-1/front." not in front
    assert '"/build/main-abc-1/new.js"' in client.get("/new").text
    assert client.get("/play").status_code == 404


@pytest.mark.parametrize("client", [True], indirect=True)
def test_after_it_the_same_page_leads_into_the_new_game_and_loads_nothing_of_the_old_one(client: TestClient):
    front = client.get("/").text
    for name in ["front.js", "front.css", "first.js"]:
        assert f'"/build/main-abc-1/{name}"' in front
        assert client.get(f"/build/main-abc-1/{name}").status_code == 200
    assert "/game.js" not in front and "/game.css" not in front and "{{" not in front
    for kept in ['id="begin"', 'id="have"', 'href="/privacy"', 'property="og:image"', 'rel="manifest"']:
        assert kept in front, kept
    play = client.get("/play")
    assert play.status_code == 200 and '"/build/main-abc-1/new.js"' in play.text and "{{build}}" not in play.text
    old = client.get("/new")
    assert (old.status_code, old.headers["location"]) == (307, "/")
