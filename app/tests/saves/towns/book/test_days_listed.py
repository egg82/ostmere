"""What the Book says of the chronicle's days (SC52): which have something, up front and by number, without their lines."""
from dataclasses import replace
from typing import Any

from sqlalchemy import Connection, event, select, update

from ashfall_app.db import towns as rows
from ashfall_app.db.tables import towns
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.records import Screen
from ashfall_app.game.save import encode
from ashfall_app.saves.towns import record
from ashfall_app.game.told import DaySpoken, Voice
from ashfall_app.engine.core.ids import LineKey
from tests.saves.towns.conftest import GAME, Town

HEADED = replace(GAME, screens=(*GAME.screens, *(Screen("ui-words", f"heading:{name}", ALWAYS, {"kind": "heading", "text": text})
                                                for name, text in (("happened", "Chronicle"), ("day_page", "Day {n}")))))


def said(name: str) -> DaySpoken:
    return DaySpoken(LineKey(name), name, Voice.TELLING, None, None, None, False, None, (), None)


def recorded(town: Town, days: tuple[int, ...]) -> None:
    """A town with one line kept on each of `days`, as the calendar counts them."""
    town.serve(catalogue=HEADED)
    town.begin()
    save = town.save()
    with town.engine.begin() as conn:
        account = conn.execute(select(towns.c.account_id)).scalar_one()
        conn.execute(update(towns).values(state=encode(replace(save, page=replace(save.page, days=days)))))
        rows.keep(conn, account, [(day, record.write(said(f"on_{day}"))) for day in days])


def part(town: Town, name: str) -> list[dict[str, Any]]:
    r = town.client.post("/api/town/book")
    assert r.status_code == 200, r.text
    return [p for c in r.json()["chapters"] if c["part"] == name for p in c["pages"]]


def test_each_day_with_something_is_listed_by_its_number_and_without_its_lines(town: Town) -> None:
    recorded(town, (0, 3, 120))
    assert [(p["day_number"], p["title"], p["lines"]) for p in part(town, "happened")] == [(2, "Day 2", []), (5, "Day 5", []), (122, "Day 122", [])]


def test_any_listed_day_opens_by_itself_and_one_with_nothing_is_not_there(town: Town) -> None:
    recorded(town, (0, 3, 120))
    opened = [town.post("/day", {"page_id": p["page"]}).json()["said"] for p in part(town, "happened")]
    assert [[x["line"] for x in day] for day in opened] == [["on_0"], ["on_3"], ["on_120"]]
    assert town.post("/day", {"page_id": "said_1"}).status_code == 404


def asked_of_the_database(town: Town, path: str, body: dict[str, Any] | None = None) -> list[str]:
    asked = list[str]()

    def heard(conn: Connection, cursor: object, statement: str, parameters: object, context: object, many: bool) -> None:
        asked.append(statement)
    event.listen(town.engine, "before_cursor_execute", heard)
    try:
        assert town.post(path, body or {}).status_code == 200
    finally:
        event.remove(town.engine, "before_cursor_execute", heard)
    return asked


def test_a_late_town_asks_the_database_no_more_for_its_days_than_a_new_one(town: Town) -> None:
    recorded(town, (0,))
    new = [len(asked_of_the_database(town, "/book")), len(asked_of_the_database(town, "/day", {"page_id": "said_0"}))]
    save = town.save()
    with town.engine.begin() as conn:
        conn.execute(update(towns).values(state=encode(replace(save, page=replace(save.page, days=tuple(range(150)))))))
    assert len(part(town, "happened")) == 150
    book, day = asked_of_the_database(town, "/book"), asked_of_the_database(town, "/day", {"page_id": "said_0"})
    assert [len(book), len(day)] == new
    assert not [s for s in book if "town_said" in s] and len([s for s in day if "town_said" in s]) == 1
    print(f"queries: book {len(book)}, day {len(day)}")
