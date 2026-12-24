"""A count a scene waits on stands beside the goal as "n of m" (F1jk n6): from the first card that adds to it, until the scene."""
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.cards import AddTo, Mark
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.source import both
from ashfall_app.design.conditions import ALWAYS, Atom, Condition, Fact, Join, Not, Op
from ashfall_app.design.ids import OPENING, BeatId, StateId, StretchId
from ashfall_app.design.records import StateDef, StateKind
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import view
from ashfall_app.story.state import Since
from tests.game.opening import plays
from tests.game.opening.player import Player, catalogue, stops
from tests.game.opening.player import begun as opening
from tests.game.shown.test_view_small import begun, book
from tests.story import small

COUNT = StateId("made_ready")
ENOUGH = Atom(Fact.STATE, COUNT, Op.AT_LEAST, 3)


def counted(when: Condition = ENOUGH, adder: Condition = ALWAYS, stretch: StretchId = OPENING) -> Catalogue:
    """One scene waits on `when`, and the walk adds to the count while it is offered."""
    made = book()
    walk = made.cards[CardId("walk")]
    walk = replace(walk, when=adder, marks=(Mark(ALWAYS, {COUNT: AddTo(1)}),))
    first = next(iter(made.beats.values()))
    beat = replace(first, id=BeatId("enough"), stretch=stretch, when=both(Atom(Fact.OPENED, stretch), when))
    return replace(made, cards={**made.cards, walk.id: walk}, beats={**made.beats, beat.id: beat},
                   states={**made.states, COUNT: StateDef(COUNT, StateKind.COUNT, (), 0, None)})


def counts(made: Catalogue, have: int = 0, seen: bool = False) -> list[tuple[int, int]]:
    save = begun(made)
    story = replace(save.story, states={**save.story.states, COUNT: have}, opened=save.story.opened | {OPENING})
    if seen:
        story = replace(story, seen={**story.seen, BeatId("enough"): Since(save.economy.time, 1)})
    got = view(replace(save, story=story), made)
    goal = wire_view(got).goal
    return [] if goal is None else [(c.have, c.of) for c in goal.tallies]


def test_the_count_stands_at_none_one_and_two_of_three() -> None:
    made = counted()
    assert [counts(made, n) for n in (0, 1, 2)] == [[(0, 3)], [(1, 3)], [(2, 3)]]


def test_it_is_gone_once_the_scene_has_come_and_never_reads_past_the_whole() -> None:
    assert counts(counted(), 3, seen=True) == []
    assert counts(counted(), 4) == [(3, 3)]


def test_nothing_is_counted_before_anything_that_adds_to_it_is_offered() -> None:
    assert counts(counted(adder=Atom(Fact.STATE, COUNT, Op.AT_LEAST, 1))) == []


@pytest.mark.parametrize(("flag", "then"), [(Not(small.flag("met")), [(0, 3)]), (small.flag("met"), [])])
def test_the_count_shows_only_while_everything_else_the_scene_waits_on_holds(flag: Condition, then: list[tuple[int, int]]) -> None:
    """As the compiler joins them: the sheet's own `&` stands inside the one with the stretch."""
    assert counts(counted(when=Join(True, (ENOUGH, flag)))) == then


def test_a_scene_that_waits_on_no_count_with_at_least_shows_none() -> None:
    assert counts(counted(when=Atom(Fact.STATE, COUNT, Op.AT_MOST, 3))) == []


def test_a_scene_of_a_later_stretch_shows_none() -> None:
    assert counts(counted(stretch=small.ONE_ID), 1) == []


Told = list[list[tuple[int, int]]]


def play(player: Player, out: Told, after: int, to: int) -> None:
    """The recorded opening goes on, and `out` takes what the goal stands beside each time it changes."""
    for row in plays.rows("base"):
        if row["kind"] != "act" or not after < row["at"] <= to:
            continue
        stops(player, iter([row]), row["at"])
        goal = wire_view(view(player.save, player.made)).goal
        now = [] if goal is None else [(c.have, c.of) for c in goal.tallies]
        if now:
            assert "knap_edge" in [r["id"] for r in player.seen] and "t_settled" not in player.save.story.seen
        if now != out[-1]:
            out.append(now)


@pytest.fixture(scope="module")
def before_it() -> tuple[Player, Told]:
    """In two parts, since the time gate times each shared fixture by itself."""
    player, out = opening(catalogue()[0]), Told([[]])
    play(player, out, -1, 300)
    return player, out


@pytest.fixture(scope="module")
def told(before_it: tuple[Player, Told]) -> Told:
    player, out = before_it
    play(player, out, 300, 500)
    assert "t_settled" in player.save.story.seen
    return out


def test_a_play_of_the_opening_counts_to_the_scene_that_waits_on_three(told: Told) -> None:
    assert told == [[], [(0, 3)], [(1, 3)], [(2, 3)], []]
