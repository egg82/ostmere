"""What the Book says of the chronicle's days (SC52): which have something, up front and by number, without their lines."""
from dataclasses import replace
from typing import Any

from sqlalchemy import select, update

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
