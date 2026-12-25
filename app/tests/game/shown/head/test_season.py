"""The season's card names the next one of the round while it counts the days left (SC45)."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Fact
from ashfall_app.design.ids import BeatId, StateId
from ashfall_app.engine.core.ids import LineKey
from ashfall_app.game.known import Seam
from ashfall_app.game.show.desk import desk
from ashfall_app.game.show.head.seasons import season
from ashfall_app.game.told import SeasonView
from ashfall_app.story.state import Said, Scene, Season
from tests.economy.towns import facts_of
from tests.game.late_save import Ids, late_save
from tests.story.conftest import made

__all__ = ["made"]

SEASON = StateId("season")


def carded(made: Catalogue, now: str, counting: bool = True, held: bool = False) -> SeasonView:
    save = late_save(Ids.of(made))
    clock = replace(save.story.season, phase=Season.COUNTING, ends_dawn=save.calendar.days + 3 if counting else None)
    unshown = (Scene(BeatId("B1"), (Said(LineKey("line"), "Text", 1),)),) if held else ()
    d = desk(replace(save, story=replace(save.story, season=clock, unshown=unshown)), made, Seam())
    d.work.facts = facts_of(made, {(Fact.OPENED, "i-1"): True, (Fact.SEEN, "K1"): True, (Fact.STATE, "season"): now})
    got = season(d)
    assert got is not None and got.season_id == now and d.held is held
    return got


@pytest.mark.parametrize(("now", "then"), [("still", "drift"), ("drift", "clear"), ("clear", "still")])
def test_the_next_one_is_named_while_the_days_are_counted(made: Catalogue, now: str, then: str) -> None:
    got = carded(made, now)
    assert got.days_left == 3 and got.next_id == then
    assert got.next and got.next == carded(made, then).name


@pytest.mark.parametrize(("counting", "held"), [(False, False), (True, True)])
def test_no_count_no_name(made: Catalogue, counting: bool, held: bool) -> None:
    got = carded(made, "still", counting, held)
    assert (got.days_left, got.next, got.next_id) == (None, None, None)


def test_a_next_one_with_no_word_is_not_sent(made: Catalogue) -> None:
    state = replace(made.states[SEASON], values=("still", "unworded"))
    got = carded(replace(made, states={**made.states, SEASON: state}), "still")
    assert (got.days_left, got.next, got.next_id) == (3, None, None)


def test_what_it_changes_is_the_lines_of_its_card(made: Catalogue) -> None:
    line = replace(made.lines["card:season_drift"][0], id="paint", text="Paint dries in half the time.", when=ALWAYS)
    said = replace(made, lines={**made.lines, "card:season_drift": (line,), "card:season_clear": ()})
    assert carded(said, "drift").changes == ("Paint dries in half the time.",)
    assert carded(said, "clear").changes == ()


def test_the_sheets_drift_says_what_it_changes(made: Catalogue) -> None:
    assert len(carded(made, "drift").changes) == 2


@pytest.mark.parametrize("name", ["still", "clear"])
def test_the_sheets_still_and_clear_come_by_themselves_with_their_days(made: Catalogue, name: str) -> None:
    assert carded(made, name).changes
    coming, drift = (made.lines[f"card:season_{s}"] for s in (name, "drift"))
    filled = [line.blanks for line in (*coming, *drift) if "n" in line.blanks]
    assert len(filled) == 2 and filled[0]["n"].sum == filled[1]["n"].sum
