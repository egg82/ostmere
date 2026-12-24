"""The two routes that only ask: they store nothing and count nothing."""
from typing import Any

from tests.economy.small import HOUR
from tests.saves.towns.conftest import SHOWN, Town

TRY: dict[str, Any] = {"trying": [{"kind": "set_rules", "owner": "player", "rules": []}]}


def ready(town: Town) -> None:
    town.begin()
    town.open()
    assert town.act(SHOWN, 0)["view"]["actions"] == 1


def test_a_preview_stores_and_counts_nothing_and_says_how_far_it_looked(town: Town):
    ready(town)
    kept = town.row()
    town.game.clock.tick(HOUR)
    r = town.post("/preview", {"after": 1, **TRY})
    assert r.status_code == 200, r.text
    got = r.json()
    assert got["kind"] == "preview" and got["until_at"] > town.save().economy.time + HOUR
    assert town.row() == kept
    assert town.open(False)["view"]["actions"] == 1


def test_an_old_count_an_answer_and_a_card_that_isnt_there_are_refused(town: Town):
    ready(town)
    kept = town.row()
    answer: dict[str, Any] = {"kind": "answer", "question": "ask", "answer": "no"}
    asked: tuple[tuple[str, dict[str, Any], str], ...] = (("/preview", {"after": 0, **TRY}, "stale"), ("/preview", {"after": 1, "trying": [answer]}, "not_offered"),
             ("/party", {"after": 0, "card": "x", "person_ids": []}, "stale"), ("/party", {"after": 1, "card": "x", "person_ids": []}, "gone"))
    for path, body, why in asked:
        r = town.post(path, body)
        assert (r.status_code, r.json()["kind"], r.json()["why"]) == (200, "refused", why), r.text
    assert town.row() == kept


def test_out_of_time_on_the_way_to_now_it_says_so_and_stores_nothing(town: Town):
    ready(town)
    kept = town.row()
    town.game.clock.tick(60 * HOUR)
    town.serve(stop=lambda: True)
    assert town.post("/preview", {"after": 1, **TRY}).json()["kind"] == "catching_up"
    assert town.row() == kept


def test_a_preview_looks_no_further_once_the_account_asks_for_something_else(town: Town):
    ready(town)
    whole = town.post("/preview", {"after": 1, **TRY}).json()["until_at"]
    polls = list[int]()

    def meanwhile() -> bool:
        """The forecast asks this as it goes on: the player presses something at the second time."""
        polls.append(1)
        if len(polls) == 2:
            assert town.post("/preview", {"after": 1, **TRY}).json()["until_at"] == whole
        return False

    town.serve(stop=meanwhile)
    assert town.post("/preview", {"after": 1, **TRY}).json()["until_at"] < whole
    assert len(polls) > 2


def test_an_action_ends_a_preview_that_is_under_way(town: Town):
    ready(town)
    whole = town.post("/preview", {"after": 1, **TRY}).json()["until_at"]
    pressed = list[Any]()

    def meanwhile() -> bool:
        if not pressed:
            pressed.append(None)
            pressed.append(town.act({"kind": "set_rules", "owner": "player", "rules": []}, 1))
        return False

    town.serve(stop=meanwhile)
    assert town.post("/preview", {"after": 1, **TRY}).json()["until_at"] < whole
    assert pressed[1]["kind"] == "view"
