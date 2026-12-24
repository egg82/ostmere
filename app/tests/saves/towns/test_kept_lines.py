"""What has been on screen is kept for "What happened" (SC52): each line once, in the order said and the words it was said in,
apart from the save."""
import json
from dataclasses import replace
from typing import Any

import pytest
from sqlalchemy import Connection, event, select, update

from ashfall_app.db import towns as rows
from ashfall_app.db.tables import town_said, towns
from ashfall_app.engine.core.ids import LineKey
from ashfall_app.game.page import LastVisit, told
from ashfall_app.game.save import decode, encode
from ashfall_app.story.state import Said
from tests.saves.towns.conftest import SHOWN, Town
from tests.saves.towns.test_coming_home import NOTHING

TALK = (Said(LineKey("told"), "as it was said", 0), Said(LineKey("late_now"), "and after it", 0))


def kept(town: Town) -> list[dict[str, Any]]:
    with town.engine.connect() as conn:
        return [json.loads(r.line) for r in conn.execute(select(town_said.c.line).order_by(town_said.c.id))]


def shown(town: Town, *lines: str) -> int:
    return town.post("/look", {**NOTHING, "talk_ids": list(lines)}).status_code


def spoken_to(town: Town) -> None:
    """A town with two lines of talk that the page hasn't had on screen, and no scene to read."""
    town.begin()
    town.open()
    town.act(SHOWN, 0)
    save = town.save()
    page = told(save.page, False, LastVisit(talk=TALK))
    with town.engine.begin() as conn:
        conn.execute(town_said.delete())
        conn.execute(update(towns).values(state=encode(replace(save, page=replace(page, days=())))))


def test_a_scene_goes_in_when_it_has_been_read_to_its_end_and_once(town: Town):
    town.begin()
    scene = town.open()["view"]["scene"]
    assert shown(town, *(x["line"] for x in scene["lines"])) == 204
    assert kept(town) == []
    town.act(SHOWN, 0)
    town.act(SHOWN, 0)
    assert [(x["line"], x["text"]) for x in kept(town)] == [(x["line"], x["text"]) for x in scene["lines"]]
    assert town.save().page.days == (town.save().calendar.days,)


def test_talk_goes_in_when_the_page_says_it_was_on_screen_and_once(town: Town):
    spoken_to(town)
    town.open(arriving=False)
    assert kept(town) == []
    for _ in range(2):
        assert shown(town, "late_now", "told") == 204
    assert [x["text"] for x in kept(town)] == ["as it was said", "and after it"]
    assert town.save().page.unkept == ()


def test_a_write_that_fails_keeps_nothing_and_the_same_report_mends_it(town: Town, monkeypatch: pytest.MonkeyPatch):
    spoken_to(town)
    before = town.row()
    real = rows.keep

    def broken(*a: Any) -> None:
        raise RuntimeError("no room")
    monkeypatch.setattr(rows, "keep", broken)
    with pytest.raises(RuntimeError):
        shown(town, "told")
    assert (kept(town), town.row()) == ([], before)
    monkeypatch.setattr(rows, "keep", real)
    shown(town, "told")
    assert [x["line"] for x in kept(town)] == ["told"]


def test_a_report_that_loses_to_another_write_is_kept_once(town: Town, monkeypatch: pytest.MonkeyPatch):
    spoken_to(town)
    real, tries = rows.replace, list[int]()

    def beaten(*a: Any) -> bool:
        tries.append(1)
        return len(tries) > 1 and real(*a)
    monkeypatch.setattr(rows, "replace", beaten)
    shown(town, "told")
    assert len(tries) == 2
    assert [x["line"] for x in kept(town)] == ["told"]


def test_what_a_new_visit_puts_away_unseen_never_goes_in(town: Town):
    spoken_to(town)
    town.open()
    assert town.save().page.unkept == ()
    shown(town, "told")
    assert kept(town) == []


def test_opening_and_looking_at_the_game_read_none_of_the_record(town: Town):
    spoken_to(town)
    shown(town, "told")
    asked = list[str]()

    def heard(conn: Connection, cursor: object, statement: str, parameters: object, context: object, many: bool) -> None:
        asked.append(statement)
    event.listen(town.engine, "before_cursor_execute", heard)
    view = town.open()["view"]
    town.open(arriving=False)
    assert asked and not [s for s in asked if "town_said" in s]
    assert "as it was said" not in json.dumps(view)


def test_a_town_from_before_the_record_loads_and_begins_it_now(town: Town):
    spoken_to(town)
    doc = json.loads(town.row()[1])
    del doc["page"]["unkept"], doc["page"]["days"]
    old = decode(json.dumps(doc))
    assert (old.page.unkept, old.page.days) == ((), ())
