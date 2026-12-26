"""`new_save` and `advance`, from the words of their docstrings."""
import random
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Facts
from ashfall_app.design.ids import StateId
from ashfall_app.economy import steps
from ashfall_app.economy.cards import send
from ashfall_app.economy.state import Economy, Finished
from ashfall_app.economy.steps import Dawn, Step
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import advance, new_save
from ashfall_app.game.going import go
from ashfall_app.game.known import Seam
from ashfall_app.game.save import decode, encode
from ashfall_app.story.state import Finish
from tests.economy.small import DAY, HAND_HOUR, HOUR, there
from tests.game.joined import FIRST, PATH, WALL, book, stands, start
from tests.story.small import TWO_ID

END = FIRST + 2 * DAY + 3 * HOUR


def test_a_new_save_is_at_its_first_instant_with_nothing_done() -> None:
    save = new_save(book(), 7, FIRST)
    assert (save.seed, save.made_under, save.actions, save.economy.time) == (7, "joined", 0, 0)
    assert (save.calendar.first_dawn, save.calendar.dawns, save.calendar.visits) == (FIRST, 0, 0)
    assert save.story.opened == {"one"} and not save.economy.cards
    assert decode(encode(save)) == save


def test_marks_are_set_before_anything_else_moves() -> None:
    save = start(book())
    came = advance(replace(save, economy=send(save.economy, PATH.id, ())), book(), 9 * HOUR)
    assert came.caught_up and [(f.card, f.stage, f.at, f.last) for f in came.finished] == [
        ("wall", 1, 5 * HOUR, False), ("wall", 2, 8 * HOUR, True)]
    path = came.save.economy.cards[CardId("path")]
    assert stands(came.save, "built") is True and path.work is not None and path.work.start_value == HAND_HOUR


def test_nothing_is_said_and_what_waits_still_waits() -> None:
    save = start(book())
    after = advance(save, book(), 9 * HOUR).save
    assert after.story.owed == (Finish(CardId("wall"), 1, None, 5 * HOUR), Finish(CardId("wall"), 2, None, 8 * HOUR))
    assert (after.calendar, after.story.unshown, after.story.journal, after.page) == (save.calendar, (), (), save.page)


def test_what_held_for_a_while_and_no_longer_has_been_seen() -> None:
    """The wood is out from 3 hours until the wall brings more at 8."""
    before, after = (advance(start(book()), book(), at).save for at in (3 * HOUR - 60, 9 * HOUR))
    assert there(after.economy, "dry_wood") == 4
    assert (before.story.fixed, after.story.fixed) == ({}, {StateId("was_out"): True})
    assert TWO_ID in after.story.opened and TWO_ID not in before.story.opened


@pytest.mark.parametrize("seed", range(4))
def test_wherever_it_is_cut_it_is_the_same_save(seed: int) -> None:
    made, rng = book(), random.Random(seed)
    save, whole, finished = start(made), advance(start(made), made, END), list[Finished]()
    for at in sorted({*rng.sample(range(1, END), 9), 3 * HOUR, 5 * HOUR, 8 * HOUR, FIRST, END}):
        came = advance(save, made, at)
        save, finished = came.save, [*finished, *came.finished]
    assert encode(save) == encode(whole.save) and tuple(finished) == whole.finished


def test_time_never_goes_back() -> None:
    save = advance(start(book()), book(), 9 * HOUR).save
    again = advance(save, book(), HOUR)
    assert again.save == save and again.caught_up and not again.finished


def test_stopped_early_it_goes_on_from_there() -> None:
    made, stops = book(), 0
    whole, came = advance(start(made), made, END), advance(start(made), made, END, lambda: True)
    assert not came.caught_up and came.save.economy.time < END
    finished = list(came.finished)
    while not came.caught_up:
        came, stops = advance(decode(encode(came.save)), made, END, lambda: True), stops + 1
        finished += came.finished
        assert stops < 100
    assert came.save == whole.save and tuple(finished) == whole.finished


def test_a_stop_that_never_says_so_changes_nothing() -> None:
    assert advance(start(book()), book(), END, lambda: False) == advance(start(book()), book(), END)


def test_each_dawn_comes_once_and_knows_whether_its_day_was_visited() -> None:
    made, seen = book(), list[tuple[int, frozenset[Dawn]]]()

    def dawn(economy: Economy, catalogue: Catalogue, facts: Facts, due: frozenset[Dawn], seed: int) -> Step:
        seen.append((economy.time, due))
        return steps.dawn(economy, catalogue, facts, due, seed)

    after = go(start(made), made, END, Seam(dawn=dawn)).save
    each = {Dawn.SEEN_WEEK, Dawn.FIRST_DAYS}
    assert seen == [(FIRST, {Dawn.VISITED, *each}), (FIRST + DAY, each), (FIRST + 2 * DAY, each)]
    assert (after.calendar.dawns, after.calendar.days, there(after.economy, "fat")) == (3, 3, 18)


def test_after_the_ending_a_season_turns_once_and_holds() -> None:
    made, turns = book(), list[int]()
    save = start(made)
    save = replace(save, calendar=replace(save.calendar, resumed=0))

    def dawn(economy: Economy, catalogue: Catalogue, facts: Facts, due: frozenset[Dawn], seed: int) -> Step:
        turns.extend([economy.time] if Dawn.TURN in due else [])
        return steps.dawn(economy, catalogue, facts, due, seed)

    after = go(save, made, FIRST + 12 * DAY, Seam(dawn=dawn)).save
    assert turns == [FIRST + 6 * DAY] and (after.calendar.dawns, after.calendar.days) == (13, 7)


def test_what_held_between_two_stops_has_been_seen() -> None:
    """The wood is out from 3 hours to 5, and nothing finishes in between."""
    made = book()
    made = replace(made, cards={**made.cards, WALL.id: replace(WALL, stages=1)})
    after = advance(start(made), made, 6 * HOUR)
    assert [f.at for f in after.finished] == [5 * HOUR] and there(after.save.economy, "dry_wood") == 4
    assert after.save.story.fixed == {StateId("was_out"): True}
