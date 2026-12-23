"""A coming home that the page hasn't said it has shown comes again after a reload (SC54, EN24)."""
from dataclasses import replace
from typing import Any

from ashfall_app.design.records import Slot
from tests.economy.small import DAY
from tests.saves.towns.conftest import GAME, SHOWN, Town
from tests.story.small import line

HOMES = (line("home_first", Slot.RETURN), line("home_second", Slot.RETURN))
"""Two openers: a return never takes the one the last return took."""
NOTHING: dict[str, list[str]] = {k: [] for k in ("card_ids", "question_ids", "page_ids", "note_ids", "other_ids")}


def back(town: Town) -> list[str]:
    """Opened again three days on."""
    town.game.clock.tick(3 * DAY)
    return home(town)


def home(town: Town) -> list[str]:
    got: Any = town.open()
    return [x["line"] for x in got["view"]["home"]]


def away(town: Town) -> list[str]:
    made = replace(GAME, lines={**GAME.lines, Slot.RETURN: HOMES}, line_ids=GAME.line_ids | {x.id for x in HOMES})
    town.serve(catalogue=made)
    town.begin()
    town.open()
    town.act(SHOWN, 0)
    return back(town)


def go_on(town: Town, lines: list[str]) -> None:
    assert town.post("/look", {**NOTHING, "talk_ids": lines}).status_code == 204


def test_a_coming_home_not_gone_on_from_is_there_at_every_reload(town: Town):
    assert away(town) == ["home_first"]
    assert home(town) == ["home_first"]
    assert home(town) == ["home_first"]


def test_a_coming_home_gone_on_from_is_not_there_after_a_reload(town: Town):
    go_on(town, away(town))
    assert home(town) == []


def test_a_new_coming_home_takes_the_place_of_one_never_gone_on_from(town: Town):
    assert away(town) == ["home_first"]
    assert back(town) == ["home_second"]
    assert home(town) == ["home_second"]
    go_on(town, ["home_second"])
    assert home(town) == []
    assert not town.save().page.unheard
