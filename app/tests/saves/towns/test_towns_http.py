"""What a page can count on (issue 1101): two pages can't undo each other, an action sent twice is done once, and a request that runs out
of time says so and loses nothing."""
import logging
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from threading import Barrier
from typing import Any

import pytest

from ashfall_app.design.conditions import ALWAYS
from ashfall_app.engine.core.ids import AnswerId, LineKey
from ashfall_app.game import api
from ashfall_app.game.actions import Refusal, Why
from ashfall_app.game.save import encode
from tests.economy.small import DAY
from tests.saves.towns.conftest import ASK, EVENING, GAME, NO, SHOWN, YES, Town
from tests.story.small import line
from tests.town.sheets import person, side, spot
from tests.town.sheets import town as pictured


def ready(town: Town) -> None:
    """Opened, with its scene read: the question can be answered against the count 1."""
    town.begin()
    town.open()
    assert town.act(SHOWN, 0)["view"]["actions"] == 1


def test_a_browser_with_nothing_is_told_so_and_an_account_with_an_old_game_alone_has_no_town(town: Town):
    assert town.post("/open", {"arriving": True}).json()["code"] == "no_account"
    town.game.begin()
    r = town.post("/open", {"arriving": True})
    assert (r.status_code, r.json()["code"]) == (404, "not_found")
    assert town.post("", EVENING).json()["kind"] == "view"
    assert len(town.client.get("/api/me").json()["saves"]) == 1


def test_a_begin_sent_twice_begins_once(town: Town):
    town.begin()
    before = town.save()
    assert town.post("", {"second_of_day": 5}).json()["view"]["at"] >= before.economy.time
    assert town.save().calendar.first_dawn == before.calendar.first_dawn


def test_two_pages_answering_in_turn_cant_undo_each_other(town: Town):
    ready(town)
    assert town.act(NO, 1)["view"]["actions"] == 2
    kept = town.row()
    second = town.act(YES, 1)
    assert (second["kind"], second["why"], second["view"]["actions"]) == ("refused", "stale", 2)
    assert town.row() == kept
    assert town.save().story.answered[ASK].answer == AnswerId("no")


def test_the_same_action_twice_is_done_once_and_changes_nothing(town: Town):
    ready(town)
    town.act(NO, 1)
    kept = town.row()
    town.game.clock.tick(5)
    again = town.act(NO, 1)
    assert (again["kind"], again["view"]["actions"]) == ("view", 2)
    assert town.row() == kept


def test_a_greyed_answer_says_why_in_the_version_of_its_reason_that_holds(town: Town):
    ready(town)
    got = town.act({**NO, "answer": "late"}, 1)
    assert (got["kind"], got["why"], got["blocked"]["reason"]) == ("refused", "greyed", "late_now")


def test_a_refusals_reason_has_words_when_the_view_has_no_such_question(town: Town):
    """The first action after a dawn is refused by the visit it began, which isn't kept, so the view is of the save before it."""
    town.begin()
    town.open()
    got = api.view(town.save(), GAME, Refusal(Why.GREYED, LineKey("late_first")))
    assert not got.questions and got.words == {"late_first": "late_now"}


def meeting(monkeypatch: pytest.MonkeyPatch) -> None:
    """The first two requests to reach `advance` wait there for each other, so both have read the same row."""
    met, real, calls = Barrier(2, timeout=5), api.advance, list[int]()

    def advance(*a: Any) -> Any:
        calls.append(1)
        if len(calls) <= 2:
            met.wait()
        return real(*a)

    monkeypatch.setattr(api, "advance", advance)


@pytest.mark.parametrize(("other", "kinds"), [(YES, ["refused", "view"]), (NO, ["view", "view"])])
def test_two_requests_at_once_on_one_row_land_one_action(
        town: Town, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, other: dict[str, Any], kinds: list[str]):
    ready(town)
    rev = town.row()[0]
    meeting(monkeypatch)

    def sent(action: dict[str, Any]) -> Any:
        return town.act(action, 1)

    with caplog.at_level(logging.INFO, "ashfall.towns"), ThreadPoolExecutor(2) as pool:
        got = list(pool.map(sent, (NO, other)))
    assert sorted(g["kind"] for g in got) == kinds
    assert town.row()[0] == rev + 1 and town.save().actions == 2
    assert [r.message for r in caplog.records].count("town.retry") == 1


def every(n: int) -> Callable[[], bool]:
    asked = list[int]()

    def stop() -> bool:
        asked.append(1)
        return len(asked) % n == 0

    return stop


def test_catching_up_in_pieces_leaves_the_save_of_one_long_run(town: Town):
    town.begin()
    town.game.clock.tick(3 * DAY)
    was = town.save()
    now = 9 * 3600 + 3 * DAY
    whole = api.visit(was, town.serve().catalogue(), now, True).save
    town.serve(every(2))
    told, reached = list[dict[str, Any]](), was.economy.time
    while (got := town.open())["kind"] == "catching_up":
        told.append(got)
        assert reached < got["reached_at"] == town.save().economy.time <= got["until_at"] == now
        assert town.save().calendar.visits == was.calendar.visits
        reached = got["reached_at"]
        assert len(told) < 200
    assert len(told) >= 2
    assert town.row()[1] == encode(whole)


def test_an_action_that_meets_a_town_far_behind_isnt_applied(town: Town):
    ready(town)
    town.game.clock.tick(3 * DAY)
    town.serve(lambda: True)
    before = town.save()
    assert town.act(NO, 1)["kind"] == "catching_up"
    assert town.save().actions == 1 and town.save().economy.time > before.economy.time


def test_a_reply_stays_through_a_reload_until_the_page_has_shown_it(town: Town):
    said = line("no_said", "ask=no")
    town.serve(catalogue=replace(GAME, lines={**GAME.lines, "ask=no": (said,)}, line_ids=GAME.line_ids | {said.id}))
    ready(town)
    town.act(NO, 1)
    held = town.save().page.unheard
    assert held == {said.id}
    town.open()
    assert held <= {s.line for s in town.save().page.last.talk}
    empty: dict[str, list[str]] = {k: [] for k in ("card_ids", "question_ids", "page_ids", "note_ids", "other_ids")}
    for _ in range(2):
        assert town.post("/look", {**empty, "talk_ids": sorted(held)}).status_code == 204
    assert town.save().page.unheard == frozenset[LineKey]() and town.save().actions == 2
    town.open()
    assert not held & {s.line for s in town.save().page.last.talk}


def test_what_was_looked_at_is_kept_and_an_id_that_isnt_in_the_game_is_not(town: Town):
    ready(town)
    body = {"card_ids": ["chore", "no_such"], "question_ids": ["ask", "no_such"], "page_ids": ["no_such"], "note_ids": [],
            "other_ids": ["ore", "work", "no_such"]}
    assert town.post("/look", body).status_code == 204
    looked = town.save().page.looked
    assert (set(looked.cards), looked.questions, looked.stores, looked.screens) == ({"chore"}, {"ask"}, {"ore"}, {"work"})
    assert not looked.read and not looked.places


def test_whom_the_towns_picture_draws_is_kept_as_met_and_nobody_it_doesnt(town: Town):
    drawn = pictured(people=[person("ann", side("well"), side("well")), person("eve", None, None)], spots=[spot("well", 1, (100, 200))])
    screens = (*(replace(s, when=ALWAYS) for s in drawn.screens), *(s for s in GAME.screens if s.kind not in ("pages", "people")))
    town.serve(catalogue=replace(GAME, screens=screens, people={**GAME.people, **drawn.people}))
    ready(town)
    assert town.post("/look", {**{k: [] for k in ("card_ids", "question_ids", "page_ids", "note_ids", "other_ids")}, "people_ids": ["ann", "eve", "no_such"]}).status_code == 204
    assert town.save().page.looked.people - set(GAME.people) == {"ann"}, "the made-up game's own are met from its start"


def test_each_phase_is_logged_with_no_account_id_and_no_words(town: Town, caplog: pytest.LogCaptureFixture):
    ready(town)
    caplog.clear()
    with caplog.at_level(logging.INFO, "ashfall.towns"):
        town.act(NO, 1)
    lines: list[dict[str, Any]] = [getattr(r, "fields") for r in caplog.records if r.message == "town.phase"]
    assert [f["phase"] for f in lines] == ["load", "forward", "act", "save", "view"]
    assert all(len(f["account"]) == 8 and f["ms"] >= 0 for f in lines)


def test_the_book_is_that_of_the_view_the_page_holds_and_moves_nothing(town: Town):
    assert town.post("/book", {}).status_code == 401
    ready(town)
    held = town.open()["view"]
    before = town.row()
    town.game.clock.tick(3 * DAY)
    got = town.post("/book", {}).json()
    assert (got["kind"], got["revision"]) == ("book", held["book"]["revision"])
    assert town.row() == before


def test_one_request_says_when_each_try_would_have_a_job_done(town: Town, caplog: pytest.LogCaptureFixture):
    ready(town)
    before = town.row()
    # an entry's times are taps, and a stage of an hour has six steps (SC23): six take it to its end
    send: dict[str, Any] = {"kind": "set_queue", "queue": [{"kind": "tap", "card": "chore", "times": 6}]}
    caplog.clear()
    with caplog.at_level(logging.INFO, "ashfall.towns"):
        got = town.post("/times", {"after": 1, "card": "chore", "trying": [NO, send, send]}).json()
    assert [getattr(r, "fields")["phase"] for r in caplog.records if r.message == "town.phase"].count("forward") == 1
    assert got["kind"] == "times"
    refused, first, second = got["whens"]
    assert refused is None, "one that can't be told shows none"
    seen = town.post("/preview", {"after": 1, "trying": [send]}).json()
    lands = next(x["lands_at"] for x in seen["landings"] if x["card"] == "chore")
    assert lands is not None and first == second == {"lands_at": lands, "until_at": lands}, "the look ends as it lands"
    assert town.row() == before
    assert town.post("/times", {"after": 0, "card": "chore", "trying": [send]}).json()["why"] == "stale"


def test_a_tap_tells_when_its_job_is_done_once_no_more_than_its_step_is_left(town: Town):
    """A tap is one step. Before the last one the job lands later than the step ends, if at all, and with the last as it ends."""
    ready(town)
    tap: dict[str, Any] = {"kind": "send", "card": "chore", "person_ids": []}
    after, taps, lands, ends = 1, 0, None, 0
    while lands != ends:
        assert taps < 24
        when = town.post("/times", {"after": after, "card": "chore", "trying": [tap]}).json()["whens"][0]
        taps, lands = taps + 1, when and when["lands_at"]
        view = town.act(tap, after)["view"]
        after, ends = view["actions"], next(c for c in view["cards"] if c["card"] == "chore")["step_ends_at"]
        assert ends is not None and (lands is None or lands >= ends)
        town.game.clock.tick(ends - view["at"])
        town.open()
    assert taps > 1 and all(c["card"] != "chore" for c in town.open()["view"]["cards"]), "it is done"
