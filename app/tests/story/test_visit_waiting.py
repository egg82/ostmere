"""What a scene waits for, which words it has and what it moves (EN12, EN18, EN19, EN21), from the requirements' words."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.conditions import ALWAYS, Atom, Condition, Fact, Not, Op
from ashfall_app.design.ids import PersonId, StateId
from ashfall_app.design.records import Move, StateKind
from ashfall_app.design.scenes.moves import Held, comes_to
from ashfall_app.economy.steps import Reopen
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE as ONE
from ashfall_app.game.visits import LookedIn
from tests.story.small import (
    TWO_ID,
    World,
    beat,
    card,
    catalogue,
    flag,
    held,
    line,
    look,
    names,
    new,
    outcome,
    owe,
    seen,
    sets,
    state,
    with_states,
)

ANN, BOB = PersonId("ann"), PersonId("bob")
FOG = replace(state("fog"), hushes=TWO_ID)


def words(got: LookedIn) -> list[str]:
    return [said.line for scene in got.scenes for said in scene.lines]


def out(**where: str) -> World:
    return World(out=where)


def test_en12_an_earlier_stretchs_scene_waits_out_the_hush() -> None:
    book = catalogue((beat("old"), beat("own", stretch=TWO_ID)), states=(FOG,), second_opens=ALWAYS)
    first = look(with_states(new(book), fog=True), book, 1)
    assert (names(first), names(look(with_states(first.save, fog=False), book))) == (["own"], ["old"])


def test_en12_a_hush_that_begins_mid_visit_stops_the_scenes_after_it() -> None:
    book = catalogue((beat("a"), beat("b"), beat("c", seen("a"), at_once=True), beat("own", stretch=TWO_ID)),
                     (line("a.1", "a", sets=sets(fog=True)),), states=(FOG,), second_opens=ALWAYS)
    first = look(new(book), book, 1)
    assert (names(first), names(look(with_states(first.save, fog=False), book))) == (["a", "own"], ["b", "c"])


def test_en12_a_hush_of_the_first_stretch_holds_nothing_of_the_second() -> None:
    book = catalogue((beat("old"), beat("later", stretch=TWO_ID)), states=(replace(FOG, hushes=beat("old").stretch),), second_opens=ALWAYS)
    assert names(look(with_states(new(book), fog=True), book, 1)) == ["old", "later"]


def test_en12_and_en22_a_hushed_scene_doesnt_keep_its_cards_result() -> None:
    book = catalogue((beat("end", stage=("hut", 1)),), (line("hut.r", "hut=well"),), (card("hut", 1, outcomes=(outcome("well"),)),),
                     (FOG,), ALWAYS)
    built = World({"hut": 1})
    first = look(with_states(owe(new(book), "hut", 1, "well"), fog=True), book, 1, built)
    second = look(with_states(first.save, fog=False), book, 0, built)
    assert (names(first), [r.lines[0].text for r in first.results]) == ([], ["hut.r"])
    assert (names(second), second.results) == (["end"], ())


@pytest.mark.parametrize(("stayed", "speaks", "plays"), [(True, False, True), (False, False, False), (True, True, False)])
def test_1209_a_scene_waits_for_nobody_it_leaves_out_unless_they_speak(stayed: bool, speaks: bool, plays: bool) -> None:
    gone = Atom(Fact.STATE, "stayed")
    told = beat("a", waits_for=(BOB,), leaves_out=((BOB, gone),))
    book = catalogue((told,), (line("a.1", "a", who="bob" if speaks else "telling"),), (card("hut"),), (state("stayed"),))
    assert names(look(with_states(new(book), stayed=stayed), book, 1, out(bob="hut"))) == (["a"] if plays else [])


def test_en18_versions_are_picked_before_the_first_line_sets_anything() -> None:
    lines = (line("a.1", "a", sets=sets(x=True)), line("a.2x", "a", 2, flag("x")), line("a.2", "a", 2),
             line("b.x", "b", 1, flag("x")), line("b.1", "b"))
    book = catalogue((beat("a"), beat("b")), lines, states=(state("x"),))
    assert words(look(new(book), book, 1)) == ["a.1", "a.2", "b.x"]


def test_en18_says_speaks_the_value_the_scene_starts_with() -> None:
    lines = (line("he.1", "he", sets=sets(who="she")), line("he.2", "he", 2), line("she.1", "she"))
    who = replace(state("who", StateKind.CHOICE), values=("he", "she"))
    book = catalogue((beat("a", says=StateId("who")), beat("b", says=StateId("who"))), lines, states=(who,))
    assert words(look(with_states(new(book), who="he"), book, 1)) == ["he.1", "he.2", "she.1"]


def test_en18_with_no_value_the_scene_is_silent_and_has_still_happened() -> None:
    who = replace(state("who", StateKind.CHOICE), values=("he",))
    book = catalogue((beat("a", says=StateId("who")), beat("b", seen("a"))), (line("he.1", "he"),), states=(who,))
    first = look(new(book), book, 1)
    assert words(first) == []
    assert names(look(first.save, book)) == ["b"]


def test_en18_and_en21_a_gift_reads_what_the_lines_set() -> None:
    gift = Move(flag("x"), StoreId("wood"), Fraction(3), False)
    book = catalogue((beat("a", moves=(gift,)),), (line("a.1", "a", sets=sets(x=True)),), states=(state("x"),))
    assert look(new(book), book, 1).scenes[0].moved == {"wood": 3 * ONE}


@pytest.mark.parametrize(("where", "plays"), [("hunt", False), (None, True)])
def test_en19_a_scene_waits_for_who_speaks_in_the_version_that_would_play(where: str | None, plays: bool) -> None:
    lines = (line("a.x", "a", 1, flag("x"), "ann"), line("a.1", "a", 1, ALWAYS, "bob"))
    book = catalogue((beat("a"),), lines, states=(state("x"),))
    world = World(out={} if where is None else {"ann": where})
    assert names(look(with_states(new(book), x=True), book, 1, world)) == (["a"] if plays else [])
    assert names(look(new(book), book, 1, world)) == ["a"]


def test_en19_somebody_only_there_is_not_waited_for_unless_named() -> None:
    book = catalogue((beat("a"), beat("b", waits_for=(BOB,))))
    assert names(look(new(book), book, 1, out(bob="hunt"))) == ["a"]


def test_en19_a_scene_the_player_is_in_waits_for_them() -> None:
    you = PersonId("player")
    book = catalogue((beat("a", who=(ANN, you)), beat("b")))
    assert names(look(new(book), book, 1, out(player="hunt"))) == ["b"]


def test_en19_it_does_not_wait_for_people_on_the_card_it_lands_on() -> None:
    you = PersonId("player")
    book = catalogue((beat("a", stage=("hut", 1), who=(ANN, you)), beat("b", stage=("shed", 1))),
                     (line("a.1", "a", who="ann"), line("b.1", "b", who="ann")), (card("hut", 2), card("shed", 2)))
    owed = owe(owe(new(book), "hut"), "shed")
    assert names(look(owed, book, 1, World({"hut": 1, "shed": 1}, {"ann": "hut", "player": "hut"}))) == ["a"]


@pytest.mark.parametrize(("needs", "stage", "plays"), [
    (seen("a"), 1, True), (flag("ready"), 1, True), (seen("a"), 2, False), (seen("other"), 1, False)])
def test_en19_it_does_not_wait_for_people_on_a_card_whose_later_stage_needs_it(needs: Condition, stage: int, plays: bool) -> None:
    book = catalogue((beat("a"),), (line("a.1", "a", who="ann"),), (card("dig", 3, {2: needs}),), (state("ready", rule=seen("a")),))
    assert names(look(new(book), book, 1, World({"dig": stage}, {"ann": "dig"}))) == (["a"] if plays else [])


def test_en19_and_en18_an_earlier_scene_can_bring_in_a_speaker_who_is_out() -> None:
    lines = (line("a.1", "a", sets=sets(x=True)), line("b.x", "b", 1, flag("x"), "ann"), line("b.1", "b"))
    book = catalogue((beat("a"), beat("b")), lines, states=(state("x"),))
    first = look(new(book), book, 1, out(ann="hunt"))
    assert (names(first), words(look(first.save, book))) == (["a"], ["b.x"])


def test_en19_and_en18_whoever_a_state_makes_speak_is_waited_for() -> None:
    who = replace(state("who", StateKind.CHOICE), values=("he", "she"))
    book = catalogue((beat("a", says=StateId("who")),), (line("he.1", "he", who="ann"), line("she.1", "she", who="bob")), states=(who,))
    away = out(ann="hunt")
    assert names(look(with_states(new(book), who="he"), book, 1, away)) == []
    assert names(look(with_states(new(book), who="she"), book, 1, away)) == ["a"]


def _take(amount: str, part: bool = False, leaves: int = 0) -> Move:
    return Move(ALWAYS, StoreId("wood"), Fraction(amount), True, part, Fraction(leaves))


@pytest.mark.parametrize(("move", "stock", "comes"), [
    (_take("5"), 3, -3), (_take("1/2", True), 3, -1.5), (_take("1", True), 3, -3), (_take("1", True, 2), 3, -1),
    (_take("5", leaves=4), 3, 0), (_take("1/2", True, 2), 3, -1), (_take("5"), 0, 0)])
def test_en21_a_take_never_takes_what_is_not_there(move: Move, stock: int, comes: float) -> None:
    assert comes_to(move, Held(stock * ONE, None)) == int(comes * ONE)


def test_en21_and_en15_the_second_scene_halves_what_the_first_left() -> None:
    half = _take("1/2", True)
    book = catalogue((beat("a", moves=(half,)), beat("b", moves=(half,))))
    got = look(new(book), book, 1, World(stores={"wood": held(8)}))
    assert [s.moved[StoreId("wood")] for s in got.scenes] == [-4 * ONE, -2 * ONE]


def test_en21_a_reopened_card_starts_again_once_the_scene_has_played() -> None:
    book = catalogue((beat("a", reopens=((Not(flag("x")), CardId("hut")), (flag("x"), CardId("shed")))),),
                     cards=(card("hut"), card("shed")), states=(state("x"),))
    world = World({"hut": 1, "shed": 1})
    look(new(book), book, 1, world)
    assert world.applied == [Reopen(CardId("hut"))]


def test_en11_days_counts_a_beat_from_its_first_time() -> None:
    again = Atom(Fact.DAYS, "a", Op.AT_LEAST, 2)
    book = catalogue((beat("a"), beat("b", again)))
    first = look(new(book), book, 1)
    second = look(first.save, book, 1)
    assert (names(second), names(look(second.save, book, 1))) == ([], ["b"])


def test_319_a_picked_scene_whose_when_an_earlier_one_ended_isnt_played_and_leaves_no_trace() -> None:
    gift = Move(ALWAYS, StoreId("wood"), Fraction(3), takes=False)
    book = catalogue((beat("a", sets=sets(gone=True)), beat("b", Not(flag("gone")), sets=sets(b_set=True), moves=(gift,)),
                      beat("c"), beat("d"), beat("e")), states=(state("gone"), state("b_set")))
    world = World()
    got = look(new(book), book, world=world)
    assert names(got) == ["a", "c"], "nothing takes its place"
    assert "b" not in got.save.story.seen and "b_set" not in got.save.story.states and not world.applied
    later = look(with_states(got.save, gone=False), book, days=1, world=world)
    assert names(later) == ["b", "d", "e"], "it was still waiting"
    assert later.save.story.states[StateId("b_set")] and len(world.applied) == 1


def test_319_a_scene_left_unread_is_shown_though_its_when_has_ended_since() -> None:
    book = catalogue((beat("a", Not(flag("gone")), sets=sets(gone=True)),), states=(state("gone"),))
    left = look(new(book), book, read=False).save
    again = look(left, book, days=1, read=False)
    assert [s.beat for s in again.save.story.unshown] == ["a"] == [s.beat for s in left.story.unshown]
    assert again.save.story.unshown == left.story.unshown and not again.scenes
