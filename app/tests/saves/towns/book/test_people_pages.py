"""The people's pages of the Book (SC52), for the player's own town over HTTP: who has one, what is on it, and when it is new."""
import json
from dataclasses import replace
from typing import Any

import pytest
from sqlalchemy import select, update

from ashfall_app.db import towns as rows
from ashfall_app.db.tables import towns
from ashfall_app.design.conditions import ALWAYS, Condition
from ashfall_app.design.ids import PersonId, StateId
from ashfall_app.design.records import Answer, Line, Screen
from ashfall_app.engine.core.ids import AnswerId, LineKey
from ashfall_app.game.save import Save, decode, encode
from ashfall_app.game.show.people import said_page
from ashfall_app.game.told import DaySpoken, Voice
from ashfall_app.saves.towns import record
from tests.saves.towns.conftest import ASK, NO, SHOWN, YES, Town
from tests.saves.towns.test_kept_lines import AFTER, SPOKEN, begun, cleared, later
from tests.story.small import flag, line, sets, state

WHO, PAGE = "worker", "person_worker"
WENT, KNOWN, OTHER = StateId("went"), StateId("known"), StateId("other")
HEADED = (Screen("ui-words", "heading:people", ALWAYS, {"kind": "heading", "text": "People"}),
          Screen("ui-words", "page_lost", ALWAYS, {"kind": "state", "text": "Gone, of {person}."}))


def _peopled(*known: Line) -> Any:
    """SPOKEN, where the worker asks the question, its answer can be changed, and `known` is what can be known of them."""
    asked = SPOKEN.questions[ASK]
    answers = tuple(replace(a, sets=sets(went=a.id == "yes")) if a.id in ("yes", "no") else a for a in asked.answers)
    turn = Answer(AnswerId("no"), (LineKey("turned"),), ALWAYS, (), (), (), sets(went=False))
    stay = Answer(AnswerId("yes"), (LineKey("stayed"),), ALWAYS, (), (), (), sets(went=True))
    more = (line("turned", "card:ask", 11), line("stayed", "card:ask", 12))
    return replace(SPOKEN, screens=(*SPOKEN.screens, *HEADED), states={**SPOKEN.states, **{s: state(s) for s in (WENT, KNOWN, OTHER)}},
                   lines={**SPOKEN.lines, "card:ask": (*SPOKEN.lines["card:ask"], *more), f"person:{WHO}": known},
                   line_ids=SPOKEN.line_ids | {x.id for x in (*more, *known)},
                   questions={**SPOKEN.questions, ASK: replace(asked, who=(PersonId(WHO),), answers=answers, changes=(stay, turn))})


PEOPLED = _peopled()


def fact(name: str, seq: int, when: Condition = ALWAYS) -> Line:
    return line(name, f"person:{WHO}", seq, when)


def pages(town: Town) -> list[dict[str, Any]]:
    r = town.client.post("/api/town/book")
    assert r.status_code == 200, r.text
    return [p for c in r.json()["chapters"] if c["part"] == "people" for p in c["pages"]]


def marks(town: Town) -> tuple[bool, bool]:
    """Whether the view says the Book has the worker's page, and that it is new."""
    book = town.open(arriving=False)["view"]["book"]
    return WHO in book["person_ids"], PAGE in book["new_page_ids"]


def reads_page(town: Town, page: str = PAGE) -> None:
    r = town.post("/look", {"card_ids": [], "question_ids": [], "page_ids": [page], "note_ids": [], "other_ids": [], "talk_ids": []})
    assert r.status_code == 204, r.text


def met(town: Town, people: frozenset[PersonId]) -> None:
    """In place of everybody, whom the made-up game starts with."""
    save = town.save()
    keep(town, replace(save, page=replace(save.page, looked=replace(save.page.looked, people=people))))


def keep(town: Town, save: Save) -> None:
    with town.engine.begin() as conn:
        conn.execute(update(towns).values(state=encode(save)))


def started(town: Town, made: Any = PEOPLED) -> None:
    """The worker's scene is there and nobody has read it."""
    town.serve(catalogue=SPOKEN)
    begun(town)
    met(town, frozenset())
    town.serve(catalogue=made)


def heard(town: Town, made: Any = PEOPLED) -> int:
    """After the scene. The worker is met, and has spoken today."""
    started(town, made)
    return town.act(SHOWN, 0)["view"]["actions"]


def now(town: Town, **states: bool) -> None:
    """The story sets these."""
    save = town.save()
    keep(town, replace(save, story=replace(save.story, states={**save.story.states, **{StateId(k): v for k, v in states.items()}})))


def test_nobody_met_has_no_part_and_a_scene_not_read_tells_nobody(town: Town) -> None:
    started(town, _peopled(fact("known", 1)))
    assert pages(town) == [] and marks(town) == (False, False)


def test_somebody_met_with_nothing_on_their_page_has_none(town: Town) -> None:
    town.serve(catalogue=PEOPLED)
    town.begin()
    cleared(town)
    met(town, frozenset({PersonId(WHO)}))
    assert pages(town) == [] and marks(town) == (False, False)


def test_who_has_spoken_has_a_page_under_their_name_with_the_days_they_spoke(town: Town) -> None:
    heard(town)
    [page] = pages(town)
    assert (page["page"], page["person"], page["title"], page["lines"], page["gone"], page["decided"]) == (PAGE, WHO, AFTER, [], [], [])
    [first] = page["day_ids"]
    later(town)
    [page] = pages(town)
    assert page["day_ids"][0] == first and len(page["day_ids"]) == 2
    assert all(town.post("/day", {"page_id": day}).json()["said"] for day in page["day_ids"])
    assert marks(town) == (True, True)


def test_the_page_is_new_until_it_is_read_and_not_again_for_a_day_or_an_answer(town: Town) -> None:
    after = heard(town)
    reads_page(town)
    assert marks(town) == (True, False)
    after = town.act(NO, after)["view"]["actions"]
    assert marks(town) == (True, False)
    town.act(YES, after)
    later(town)
    assert marks(town) == (True, False)
    assert len(pages(town)[0]["day_ids"]) == 2


def test_what_they_asked_has_the_answer_that_stands_and_none_before_it_is_given(town: Town) -> None:
    after = heard(town)
    assert pages(town)[0]["decided"] == []
    after = town.act(NO, after)["view"]["actions"]
    [asked] = pages(town)[0]["decided"]
    assert (asked["question"], asked["button"], asked["change"]) == ("ask", "turned", True)
    town.act(YES, after)
    assert [q["button"] for q in pages(town)[0]["decided"]] == ["stayed"]


def test_what_somebody_else_asked_is_not_on_their_page(town: Town) -> None:
    town.act(NO, heard(town))
    town.serve(catalogue=replace(PEOPLED, questions={**PEOPLED.questions, ASK: replace(PEOPLED.questions[ASK], who=())}))
    assert [(p["person"], p["decided"]) for p in pages(town)] == [(WHO, [])]


def test_an_answer_that_can_be_changed_no_more_still_stands_as_it_was_changed(town: Town) -> None:
    after = heard(town)
    after = town.act(NO, after)["view"]["actions"]
    town.act(YES, after)
    shut = PEOPLED.questions[ASK]
    town.serve(catalogue=replace(PEOPLED, questions={**PEOPLED.questions, ASK: replace(shut, until=flag("other"))}))
    assert [(q["button"], q["change"]) for q in pages(town)[0]["decided"]] == [("stayed", False)]


def test_what_is_known_stands_in_order_and_each_change_makes_the_page_new(town: Town) -> None:
    heard(town, _peopled(fact("one_later", 1, flag("other")), fact("one", 1), fact("two", 2, flag("known"))))
    assert [x["text"] for x in pages(town)[0]["lines"]] == ["one"]
    reads_page(town)
    now(town, known=True)
    assert [x["text"] for x in pages(town)[0]["lines"]] == ["one", "two"] and marks(town) == (True, True)
    reads_page(town)
    assert marks(town) == (True, False)
    now(town, other=True)
    assert [x["text"] for x in pages(town)[0]["lines"]] == ["one_later", "two"] and marks(town) == (True, True)
    assert pages(town)[0]["gone"] == []


def test_what_is_gone_is_said_once_until_it_is_read(town: Town) -> None:
    heard(town, _peopled(fact("one", 1), fact("two", 2, flag("known"))))
    now(town, known=True)
    reads_page(town)
    now(town, known=False)
    assert pages(town)[0]["gone"] == [f"Gone, of {AFTER}."] and marks(town) == (True, True)
    reads_page(town)
    assert pages(town)[0]["gone"] == [] and marks(town) == (True, False)


def test_what_the_player_never_read_isnt_missed(town: Town) -> None:
    heard(town, _peopled(fact("one", 1, flag("known"))))
    now(town, known=True)
    now(town, known=False)
    assert pages(town)[0]["gone"] == []


@pytest.mark.parametrize("field", ["spoke", "known"])
def test_a_save_from_before_the_pages_opens_with_no_days_listed(town: Town, field: str) -> None:
    heard(town)
    doc: Any = json.loads(town.row()[1])
    del (doc["page"] if field == "spoke" else doc["page"]["looked"])[field]
    old = decode(json.dumps(doc))
    assert (old.page.spoke if field == "spoke" else old.page.looked.known) == {}
    assert old.page.days == town.save().page.days


def test_each_days_lines_say_by_id_who_said_them_and_the_persons_days_are_those_with_theirs(town: Town) -> None:
    heard(town)
    later(town)
    save = town.save()
    quiet = save.calendar.days + 1
    keep(town, replace(save, page=replace(save.page, days=(*save.page.days, quiet))))
    with town.engine.begin() as conn:
        rows.keep(conn, conn.execute(select(towns.c.account_id)).scalar_one(), [(quiet, record.write(DaySpoken(
            LineKey("quiet"), "quiet", Voice.TELLING, None, None, None, False, None, (), None)))])
    listed = [said_page(day) for day in town.save().page.days]
    who = {day: {x["person"] for x in town.post("/day", {"page_id": day}).json()["said"]} for day in listed}
    [page] = pages(town)
    assert len(listed) == 3 and page["day_ids"] == [day for day in listed if WHO in who[day]] == listed[:2]
    met_now = town.open(arriving=False)["view"]["book"]["person_ids"]
    assert set().union(*who.values()) - {None} <= set(met_now)
