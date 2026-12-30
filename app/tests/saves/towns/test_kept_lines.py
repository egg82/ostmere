"""What is said on screen is kept for "What happened" (SC52): each line once, when it has been on screen (ruling 572a), apart
from the save. Nothing of a scene, or held back by one, before the scene has been read."""
import json
from dataclasses import replace
from typing import Any

import pytest
from sqlalchemy import Connection, event, select, text, update
from sqlalchemy.exc import IntegrityError

from ashfall_app.db import towns as rows
from ashfall_app.db.tables import town_said, towns
from ashfall_app.design.conditions import ALWAYS, Not
from ashfall_app.design.cards import SetTo
from ashfall_app.design.records import Line, Screen, Slot
from ashfall_app.design.ids import BeatId, StateId
from ashfall_app.engine.core.ids import LineKey
from ashfall_app.game.save import decode, encode
from ashfall_app.story.state import Result
from tests.economy.small import DAY, HOUR
from tests.saves.towns.conftest import GAME, NO, SHOWN, Town
from tests.story.small import flag, line, state

NAMED, CHATTED = StateId("named"), StateId("chatted")
BEFORE, AFTER = "a stranger", "Ann"
SAID = (line("gives", "built_scene", 1, who="worker", sets={NAMED: SetTo(True)}), line("then", "built_scene", 2, who="worker"),
        line("chat", Slot.CHATTER, who="worker", sets={CHATTED: SetTo(True)}), line("left", Slot.CHATTER, 2, who="worker", when=Not(flag("chatted"))), line("replied", "ask=no", who="worker"), line("home_first", Slot.RETURN, who="worker"),
        line("home_second", Slot.RETURN, who="worker"), line("walked", "path@1", who="worker"))


def _spoken() -> Any:
    """GAME with one person who is named by the first line of its scene, and a line of theirs from each thing that speaks. The visit with
    the scene leaves the second line of chatter (EN72), which has nothing to say once the first has been on screen."""
    where: dict[Any, tuple[Line, ...]] = {w: tuple(x for x in SAID if x.where == w) for w in {x.where for x in SAID}}
    people = (Screen("people", "worker", flag("named"), {"name": AFTER}), Screen("people", "worker", ALWAYS, {"name": BEFORE}))
    return replace(GAME, lines={**GAME.lines, **where}, line_ids=GAME.line_ids | {x.id for x in SAID},
                   states={**GAME.states, NAMED: state("named"), CHATTED: state("chatted")}, screens=(*GAME.screens, *people))


SPOKEN = _spoken()


def kept(town: Town) -> list[dict[str, Any]]:
    with town.engine.connect() as conn:
        found = conn.execute(select(town_said.c.day, town_said.c.line).order_by(town_said.c.id))
        return [{"day": r.day, **json.loads(r.line)} for r in found]


def lines(town: Town) -> list[str]:
    return [x["line"] for x in kept(town)]


def cleared(town: Town) -> None:
    """A town is begun over HTTP and then put in the state wanted, so what its first look told is taken out."""
    with town.engine.begin() as conn:
        conn.execute(town_said.delete())


def begun(town: Town) -> Any:
    """Opened for the first time: the scene is there to be read, and the chatter waits behind it."""
    town.serve(catalogue=SPOKEN)
    town.begin()
    cleared(town)
    return town.open()["view"]


def read(town: Town) -> None:
    begun(town)
    town.reads(town.act(SHOWN, 0))


def later(town: Town) -> list[str]:
    """Opened again three days on."""
    town.game.clock.tick(3 * DAY)
    return [x["line"] for x in town.reads(town.open())["view"]["home"]]


def test_nothing_of_a_scene_or_held_back_by_one_goes_in_before_it_is_read(town: Town):
    view = begun(town)
    assert [x["line"] for x in view["scene"]["lines"]] == ["gives", "then"] and view["talk"] == []
    town.open(arriving=False)
    assert kept(town) == []
    answer = town.act(SHOWN, 0)
    assert [x["line"] for x in kept(town)] == ["gives", "then"]
    town.reads(answer)
    assert [(x["line"], x["name"]) for x in kept(town)] == [("gives", AFTER), ("then", AFTER), ("chat", AFTER)]
    today = town.save().calendar.days
    assert {x["day"] for x in kept(town)} == {today} and town.save().page.days == (today,)
    assert town.save().page.unkept == ()


def test_a_coming_home_told_before_the_scene_is_read_goes_in_as_it_was_told(town: Town):
    begun(town)
    assert later(town) == ["home_first"]
    assert [(x["line"], x["name"]) for x in kept(town)] == [("home_first", BEFORE)]
    assert AFTER not in json.dumps(kept(town))


def test_a_job_that_ended_after_an_unread_scene_goes_in_after_it(town: Town):
    begun(town)
    later(town)
    town.reads(town.act(SHOWN, 0))
    assert [x["line"] for x in kept(town)][:4] == ["home_first", "gives", "then", "walked"]


def test_a_coming_home_and_talk_go_in_once_they_have_been_on_screen(town: Town):
    read(town)
    first = town.save().calendar.days
    assert later(town) == ["home_first"]
    today = town.save().calendar.days
    there = lines(town)
    assert there == ["gives", "then", "chat", "home_first", "walked"]
    assert [x["day"] for x in kept(town)] == [first, first, first, today, today] and town.save().page.days == (first, today)
    town.reads(town.open())
    town.reads(town.open(arriving=False))
    assert lines(town) == there


def test_a_reply_goes_in_once_shown_and_the_same_request_again_adds_nothing(town: Town):
    read(town)
    for _ in range(2):
        town.reads(town.act(NO, 1))
    assert lines(town) == ["gives", "then", "chat", "replied"]
    town.act(SHOWN, 0)
    assert lines(town) == ["gives", "then", "chat", "replied"]


def test_a_finished_cards_words_go_in_once_they_have_been_on_screen(town: Town):
    read(town)
    town.game.clock.tick(3 * HOUR)
    answer = town.open(arriving=False)
    assert [x["line"] for e in answer["view"]["ended"] for x in e["lines"]] == ["walked"]
    assert lines(town) == ["gives", "then", "chat"]
    town.reads(answer)
    assert lines(town) == ["gives", "then", "chat", "walked"]
    town.reads(town.open(arriving=False))
    assert lines(town) == ["gives", "then", "chat", "walked"]


def test_a_write_that_fails_keeps_nothing_and_the_next_one_keeps_it(town: Town):
    read(town)
    town.game.clock.tick(3 * DAY)
    answer = town.open()
    before, there = town.row(), lines(town)
    with town.engine.begin() as conn:
        conn.execute(text("ALTER TABLE town_said ADD CONSTRAINT no_room CHECK (false) NOT VALID"))
    with pytest.raises(IntegrityError):
        town.reads(answer)
    assert (lines(town), town.row()) == (there, before)
    with town.engine.begin() as conn:
        conn.execute(text("ALTER TABLE town_said DROP CONSTRAINT no_room"))
    town.reads(answer)
    assert lines(town) == [*there, "home_first", "walked"]


def test_a_report_that_loses_to_another_devices_write_is_kept_once(town: Town, monkeypatch: pytest.MonkeyPatch):
    read(town)
    town.game.clock.tick(3 * DAY)
    answer = town.open()
    real, tries = rows.land, list[int]()

    def beaten(conn: Connection, account_id: int, rev: int, *a: Any, **k: Any) -> rows.Landed:
        """The first write goes over a row that has moved on."""
        tries.append(1)
        return real(conn, account_id, rev - 1 if len(tries) == 1 else rev, *a, **k)
    monkeypatch.setattr(rows, "land", beaten)
    town.reads(answer)
    assert len(tries) == 2
    assert lines(town) == ["gives", "then", "chat", "home_first", "walked"]


def test_a_day_is_read_back_in_the_order_told_and_the_words_told(town: Town):
    served = town.serve(catalogue=SPOKEN)
    town.begin()
    cleared(town)
    town.open()
    town.reads(town.act(SHOWN, 0))
    with town.engine.connect() as conn:
        account = conn.execute(select(towns.c.account_id)).scalar_one()
    day = served.day(account, town.save().calendar.days)
    assert [(str(x.line), x.text, x.name) for x in day] == [(n, n, AFTER) for n in ("gives", "then", "chat")]
    assert served.day(account, town.save().calendar.days + 1) == ()


def test_opening_and_looking_at_the_game_read_none_of_the_record(town: Town):
    read(town)
    asked = list[str]()

    def heard(conn: Connection, cursor: object, statement: str, parameters: object, context: object, many: bool) -> None:
        asked.append(statement)
    event.listen(town.engine, "before_cursor_execute", heard)
    view = town.open(arriving=False)["view"]
    assert asked and not [s for s in asked if "town_said" in s]
    assert '"line": "gives"' not in json.dumps({k: v for k, v in view.items() if k != "stood"})   # the strip's own lines come from the save


def test_a_town_from_before_the_record_loads_and_begins_it_with_what_is_told_next(town: Town):
    read(town)
    doc = json.loads(town.row()[1])
    del doc["page"]["unkept"], doc["page"]["days"]
    old = json.dumps(doc)
    assert (decode(old).page.unkept, decode(old).page.days) == ((), ())
    with town.engine.begin() as conn:
        conn.execute(town_said.delete())
        conn.execute(update(towns).values(state=old))
    town.open(arriving=False)
    assert lines(town) == []
    assert later(town) == ["home_first"]
    assert lines(town) == ["home_first", "walked"]


def test_a_second_telling_of_a_line_waits_for_its_scene_and_then_goes_in(town: Town):
    begun(town)
    town.game.clock.tick(3 * HOUR)
    town.open(arriving=False)
    save = town.save()
    (told,) = [e for e in save.page.last.ended if e.result.lines]
    scene_at = save.page.happened[BeatId("built_scene")]
    assert isinstance(told.result, Result) and told.result.finish.at > scene_at
    before = replace(told, result=replace(told.result, finish=replace(told.result.finish, at=scene_at)))
    last = replace(save.page.last, ended=(before, *save.page.last.ended))
    again = replace(save, page=replace(save.page, last=last, unkept=(*save.page.unkept, LineKey("walked"))))
    with town.engine.begin() as conn:
        conn.execute(update(towns).values(state=encode(again)))
    town.reads(town.open(arriving=False))
    assert lines(town) == ["walked"]
    town.reads(town.act(SHOWN, 0))
    assert lines(town).count("walked") == 2


def test_a_jobs_line_after_an_unread_scene_is_nowhere_before_it_is_read_and_told_once(town: Town):
    lands = SPOKEN.beats[BeatId("built_scene")].lands
    where = f"{lands.card}@{lands.stage}"
    after = replace(line("settled", where, 9), after_scene=True)
    town.serve(catalogue=replace(SPOKEN, lines={**SPOKEN.lines, where: (*SPOKEN.lines.get(where, ()), after)}, line_ids=SPOKEN.line_ids | {after.id}))
    town.begin()
    cleared(town)
    first = town.open()["view"]
    town.game.clock.tick(3 * DAY)
    second = town.open()["view"]
    for view in (first, second):
        assert view["scene"]["more"] and "settled" not in json.dumps(view)
    town.reads(town.act(SHOWN, 0))
    third = town.open(arriving=False)["view"]
    assert [x["line"] for e in third["ended"] for x in e["lines"]].count("settled") == 1
    town.reads(town.open(arriving=False))
    assert lines(town).count("settled") == 1 and lines(town).index("gives") < lines(town).index("settled")
