"""The story turns the seasons (EN63). A sign on day 0 gives the winter three days, and `old` is a scene that the turn waits for."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Condition, Fact, Join, Op
from ashfall_app.design.ids import BeatId, StateId
from ashfall_app.design.records import StateKind
from ashfall_app.game.calendar import DAY
from ashfall_app.game.save import Save, encode
from ashfall_app.game.going import go
from ashfall_app.game.known import Seam
from ashfall_app.story.state import Season, SeasonClock, Since
from tests.story.small import World, beat, both, catalogue, flag, look, names, new, seen, sets, state

NOT_YET = both(seen("sign"), Atom(Fact.STATE, "season", Op.IS_NOT, "winter"))


def after(days: int) -> Condition:
    return Atom(Fact.SIGN, "sign", Op.AT_LEAST, days)


def plain(days: int) -> Condition:
    return Atom(Fact.DAYS, "sign", Op.AT_LEAST, days)


def book(count: Condition = after(3), old: Condition = ALWAYS) -> Catalogue:
    return catalogue(
        (beat("sign"), beat("old", both(NOT_YET, old)), beat("turning", both(count, seen("old"), NOT_YET), light=True, sets=sets(season="winter"))),
        states=(state("season", StateKind.CHOICE), state("ready"), state("held_up")))


def signed(made: Catalogue) -> Save:
    got = look(new(made), made)
    assert names(got) == ["sign"]
    return got.save


def went(save: Save, made: Catalogue, *days: int) -> list[list[str]]:
    """What each visit plays, so many dawns after the one before it."""
    played = list[list[str]]()
    for n in days:
        got = look(moved(save, made, n), made)
        save = got.save
        played.append(names(got))
    return played


def moved(save: Save, made: Catalogue, dawns: int) -> Save:
    return go(save, made, save.calendar.first_dawn + (save.calendar.dawns + dawns - 1) * DAY, World().seam()).save if dawns else save


def test_it_turns_at_the_light_that_ends_the_count() -> None:
    made = book()
    assert went(signed(made), made, 1, 1, 1) == [["old"], [], ["turning"]]


@pytest.mark.parametrize("away", [3, 5, 40])
def test_a_count_that_runs_out_while_the_player_is_away_waits_for_a_visit_on_its_last_day(away: int) -> None:
    """Coming back is that visit, however late. The season turns at the light after it."""
    made = book()
    assert went(signed(made), made, 1, away - 1, 0, 1) == [["old"], [], [], ["turning"]]


def test_a_visit_on_the_last_day_is_enough_whatever_was_missed_before_and_after() -> None:
    made = book()
    assert went(signed(made), made, 1, 1, 9) == [["old"], [], ["turning"]]


@pytest.mark.parametrize(("gaps", "turns_on"), [((1, 1, 1, 1), 3), ((2, 3, 1), 5), ((2, 1, 5), 3), ((5, 1), 6), ((5, 5), 10), ((1, 1, 40), 42)])
def test_it_turns_on_the_day_the_sheets_reader_turns_it(gaps: tuple[int, ...], turns_on: int) -> None:
    """The days and answers of the reader's own table, tests/tools/reset/test_reset_sheets_pace.py."""
    made = catalogue((beat("sign"), beat("turning", both(after(3), NOT_YET), light=True, sets=sets(season="winter"))),
                     states=(state("season", StateKind.CHOICE),))
    played = went(signed(made), made, *gaps)
    assert [sum(gaps[:n + 1]) for n, got in enumerate(played) if "turning" in got] == [turns_on]


def test_days_is_plain_in_a_scene_that_turns_the_season() -> None:
    """Three days have passed, however few of them the player saw."""
    made = book(plain(3))
    assert went(signed(made), made, 1, 4) == [["old"], ["turning"]]
    assert signed(made).story.season.ends_dawn is None


def test_a_states_rule_may_count_by_a_sign() -> None:
    made = catalogue((beat("sign"), beat("told", flag("due"), light=True)),
                     states=(state("due", rule=after(3)),))
    assert went(signed(made), made, 1, 4, 0, 1) == [[], [], [], ["told"]]


def test_the_count_sits_until_the_old_seasons_scene_has_played() -> None:
    made = book(old=Atom(Fact.VISITED, "sign", Op.AT_LEAST, 5))
    assert went(signed(made), made, 1, 1, 1, 1, 1, 1) == [[], [], [], [], ["old"], ["turning"]]


def test_a_scene_that_needs_the_new_season_turns_it_before_the_count_ends() -> None:
    made = book(Join(False, (after(3), flag("ready"))))
    ready = signed(made)
    ready = replace(ready, story=replace(ready.story, states={**ready.story.states, StateId("ready"): True}))
    assert went(ready, made, 1, 1) == [["old"], ["turning"]]


def test_the_clock_says_when_the_count_ends_then_that_it_sits_then_when_the_season_turned() -> None:
    made = book()
    save = signed(made)
    assert save.story.season == SeasonClock(Since(0, 0), 3, Season.COUNTING, 0, 0)
    first = look(moved(save, made, 1), made).save
    sat = moved(first, made, 4)
    assert sat.story.season == SeasonClock(Since(0, 0), 3, Season.HELD, 0, 1)
    back = look(sat, made).save
    turned = look(moved(back, made, 1), made).save
    assert turned.story.season == SeasonClock(Since(6, 4), None, Season.HELD, 1, 5)


def test_of_two_counts_the_first_to_run_out_shows() -> None:
    assert signed(book(Join(False, (after(5), after(3))))).story.season.ends_dawn == 3


def test_a_season_that_turned_on_the_day_of_its_sign_shows_no_count() -> None:
    made = book(Join(False, (after(3), ALWAYS)))
    made = replace(made, beats={n: replace(b, lands=made.beats[BeatId("old")].lands) for n, b in made.beats.items()})
    save = look(look(signed(made), made).save, made).save
    assert save.story.season == SeasonClock(Since(0, 1), None, Season.HELD, 1, 0)


def test_a_way_cut_anywhere_gives_the_same_save() -> None:
    made, end = book(), 6 * DAY + 60
    save = look(moved(signed(made), made, 1), made).save
    whole, cut = go(save, made, end, Seam()).save, save
    for at in range(0, end, 31_000):
        cut = go(cut, made, at, Seam()).save
    cut = go(cut, made, end, Seam()).save
    assert cut.economy.time == end and encode(cut) == encode(whole)
    assert whole.story.season == SeasonClock(Since(0, 0), 3, Season.HELD, 0, 1)
