"""EN64 and EN65: a season that the story turns on a visit reaches the economy, and its days are counted from there."""
from dataclasses import replace

import pytest

from ashfall_app.design.cards import Again, Card, EachSeason
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Facts, Value
from ashfall_app.design.ids import StateId
from ashfall_app.design.records import StateKind
from ashfall_app.economy import steps
from ashfall_app.economy.cards import state_of
from ashfall_app.economy.state import CardState, Economy
from ashfall_app.economy.steps import Dawn
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game import going
from ashfall_app.game.api import advance, visit
from ashfall_app.game.calendar import Calendar, paid_on
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.story.state import Since
from tests.economy.small import DAY
from tests.game.joined import FIRST, book, job, start
from tests.story import small as story
from tests.story.small import flag, sets


def seasons() -> Catalogue:
    season = story.state("season", StateKind.CHOICE)
    turn = story.beat("turns", when=flag("built"), sets=sets(season="drift"))
    runs: Card = job("runs", 1, again=EachSeason("drift"))
    nets: Card = job("nets", 1, again=Again.NIGHT)
    return book(runs, nets, beats=(turn,), states=(replace(season, values=("clear", "drift")),))


def with_done(save: Save, **states: Value) -> Save:
    cards = {CardId(name): CardState(stage=1) for name in ("runs", "nets")}
    return story.with_states(replace(save, economy=replace(save.economy, cards=cards)), **states)


def stage(save: Save, name: str) -> int:
    return state_of(save.economy, CardId(name)).stage


def test_a_season_the_story_turns_starts_its_cards_afresh_once_and_leaves_the_nights_cards():
    made = seasons()
    save = with_done(start(made), season="clear", built=True)
    turned = visit(save, made, 100, True).save
    assert turned.story.states[StateId("season")] == "drift" and stage(turned, "runs") == 0 and stage(turned, "nets") == 1
    again = visit(with_done(turned), made, 200, True).save
    assert stage(again, "runs") == 1


def test_time_alone_turns_no_season():
    made = seasons()
    save = with_done(start(made), season="clear", built=True)
    assert stage(advance(save, made, 100).save, "runs") == 1


def falls_due(visited: tuple[int, ...], days: int = 24) -> dict[int, Dawn]:
    """By the day of the season, its first being the day it turned."""
    found = dict[int, Dawn]()
    for day in range(1, days):
        seen = tuple(d for d in (0, *visited) if d < day)
        if what := paid_on(Calendar(FIRST, dawns=day, days=day, visited_days=seen), Since(0, 1)):
            found[day + 1] = what
    return found


def test_the_tenth_day_and_every_seventh_after_it():
    assert falls_due(tuple(range(1, 24))) == {10: Dawn.TENTH_DAY, 17: Dawn.WEEK, 24: Dawn.WEEK}


@pytest.mark.parametrize(("visited", "due"), [((), []), ((1,), []), ((2,), [10]), ((8,), [10]), ((9,), [17]), ((2, 20), [10, 24])])
def test_a_week_nobody_looked_in_asks_for_nothing(visited: tuple[int, ...], due: list[int]):
    assert list(falls_due(visited)) == due


def test_the_dawn_of_the_tenth_day_tells_the_economy():
    """A sixteen-day season from the save's own dawns, a visit every day."""
    made, told = seasons(), list[tuple[int, Dawn]]()
    save = with_done(start(made), season="clear", built=True)

    def dawn(economy: Economy, catalogue: Catalogue, facts: Facts, due: frozenset[Dawn], seed: int) -> steps.Step:
        told.extend((round((economy.time - FIRST) / DAY) + 2, what) for what in due if what in (Dawn.TENTH_DAY, Dawn.WEEK))
        return steps.dawn(economy, catalogue, facts, due, seed)
    save = visit(save, made, 100, True).save
    for day in range(15):
        now = FIRST + day * DAY + 100
        save = visit(going.go(save, made, now, Seam(dawn=dawn)).save, made, now, True).save
    assert told == [(10, Dawn.TENTH_DAY)]
