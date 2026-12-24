"""What happened is read in the Book (SC52, ruling 421): a page a day, newest last, its words asked for as it is opened, in the
order they were said, never new, for the player's own town alone."""
from dataclasses import replace
from typing import Any

from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.records import Screen
from tests.saves.towns.conftest import EVENING, SHOWN, Town
from tests.saves.towns.test_kept_lines import SPOKEN, cleared, kept, later

WORDS = (("happened", "What happened"), ("day_page", "Day {n}"))
TITLED = replace(SPOKEN, screens=(*SPOKEN.screens, *(Screen("ui-words", f"heading:{i}", ALWAYS, {"kind": "heading", "text": t})
                                                     for i, t in WORDS)))


def two_days(town: Town) -> list[int]:
    """A town whose first day holds a scene and a line after it, and a later day a coming home. The days that have a page."""
    town.serve(catalogue=TITLED)
    town.begin()
    cleared(town)
    town.open()
    town.reads(town.act(SHOWN, 0))
    later(town)
    return list(town.save().page.days)


def book(town: Town) -> list[dict[str, Any]]:
    r = town.client.post("/api/town/book")
    assert r.status_code == 200, r.text
    return [c for c in r.json()["chapters"] if c["part"] == "happened"]


def day(town: Town, page_id: str, page: Any = None) -> Any:
    return town.post("/day", {"page_id": page_id}, page)


def test_the_book_has_a_page_for_each_day_with_no_words_and_never_new(town: Town):
    days = two_days(town)
    assert len(days) == 2
    [chapter] = book(town)
    assert chapter["title"] == "What happened"
    assert [(p["page"], p["title"], p["lines"]) for p in chapter["pages"]] == [(f"said_{d}", f"Day {d + 2}", []) for d in days]
    view = town.open(arriving=False)["view"]
    assert not {f"said_{d}" for d in days} & set(view["book"]["new_page_ids"])


def test_the_part_is_there_before_anything_has_been_said(town: Town):
    town.serve(catalogue=TITLED)
    town.begin()
    town.open()
    [chapter] = book(town)
    assert chapter["pages"] == []


def test_a_days_page_is_its_lines_in_the_order_said(town: Town):
    days = two_days(town)
    for d in days:
        got = day(town, f"said_{d}")
        assert got.status_code == 200, got.text
        assert got.json()["kind"] == "day" and got.json()["page_id"] == f"said_{d}"
        assert [(x["line"], x["name"], x["text"]) for x in got.json()["lines"]] == [
            (x["line"], x["name"], x["text"]) for x in kept(town) if x["day"] == d]
    assert [x["line"] for x in day(town, f"said_{days[0]}").json()["lines"]] == ["gives", "then", "chat"]


def test_a_day_that_is_not_there_is_not_found(town: Town):
    days = two_days(town)
    for wrong in (f"said_{max(days) + 1}", f"said_0{days[0]}", str(days[0]), "day_0_1"):
        got = day(town, wrong)
        assert (got.status_code, got.json()["code"]) == (404, "not_found"), wrong


def test_another_account_reads_none_of_it(town: Town):
    first, last = two_days(town)
    other = town.game.stranger()
    assert day(town, f"said_{first}", other).status_code == 401
    assert town.post("", EVENING, other).status_code == 200
    got = day(town, f"said_{last}", other)
    assert (got.status_code, got.json()["code"]) == (404, "not_found")
    theirs = day(town, f"said_{first}", other)
    assert "gives" not in [x["line"] for x in theirs.json().get("lines", [])]
