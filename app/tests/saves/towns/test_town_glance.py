"""The front page's line for an account's game (GET /api/town/glance): the town's name and the goal as the last request left them.
Looking moves nothing and begins no visit, and a browser with no game is told so. And the other such read, GET /api/town/credits
(SC79): names and licences and nothing else."""
import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.game import api
from tests.saves.towns.conftest import HOUR, Town


def test_credits_are_names_and_licences_alone(town: Town, monkeypatch: pytest.MonkeyPatch):
    def found(_catalogue: Catalogue) -> tuple[tuple[str, str], ...]:
        return (("Ann", "CC BY 4.0"),)

    monkeypatch.setattr(api, "credits", found)
    r = town.client.get("/api/town/credits")
    assert (r.status_code, r.json()["code"]) == (401, "no_account")
    town.begin()
    r = town.client.get("/api/town/credits")
    assert r.status_code == 200, r.text
    assert r.json() == {"credits": [{"name": "Ann", "licence": "CC BY 4.0"}]}


def test_a_browser_with_nothing_and_an_account_with_no_town_are_told_so(town: Town):
    r = town.client.get("/api/town/glance")
    assert (r.status_code, r.json()["code"]) == (401, "no_account")
    assert town.client.post("/api/saves").status_code == 200   # an old game, and so an account
    r = town.client.get("/api/town/glance")
    assert (r.status_code, r.json()["code"]) == (404, "not_found")


def test_a_glance_says_what_the_view_says_and_moves_nothing(town: Town):
    town.begin()
    view = town.open()["view"]
    stored = town.row()
    town.game.clock.tick(30 * HOUR)   # a look that moved the town to now would write the row
    r = town.client.get("/api/town/glance")
    assert r.status_code == 200, r.text
    assert r.json() == {"town": view["town"], "goal_text": view["goal"] and view["goal"]["text"]}
    assert town.row() == stored
