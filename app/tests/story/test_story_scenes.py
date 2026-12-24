"""EN9, EN12 and EN15 to EN22: one small save, looked in on once or twice, and what plays."""
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.conditions import ALWAYS, Atom, Fact, Not, Op
from ashfall_app.design.effects import Bound
from ashfall_app.design.ids import BeatId, PersonId, StateId
from ashfall_app.design.records import Clear, Move
from ashfall_app.design.scenes.landing import stops
from ashfall_app.economy.steps import Reopen
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE as ONE
from ashfall_app.game.calendar import since
from ashfall_app.game.known import NothingKnown
from ashfall_app.story.reading import Working
from ashfall_app.story.state import Since
from ashfall_app.story.steps import shown
from tests.story.small import (TWO_ID, World, beat, both, card, catalogue, flag, held, line, look, names, new, outcome, owe, seen,
                               sets, state, with_states)

A = StoreId("a")


def test_en15_five_waiting_scenes_give_three_then_two() -> None:
    book = catalogue(tuple(beat(f"b{n}") for n in range(5)))
    first = look(new(book), book)
    assert names(first) == ["b0", "b1", "b2"]
    assert names(look(first.save, book)) == ["b3", "b4"]


def test_en15_what_cards_brought_comes_on_top_in_story_order() -> None:
    book = catalogue((beat("b0"), beat("c", stage=("job", 1)), beat("b1"), beat("b2"), beat("b3")), cards=(card("job"),))
    assert names(look(new(book), book, world=World({"job": 1}))) == ["b0", "c", "b1", "b2"]


def test_en15_a_scene_that_another_opens_waits_even_when_it_opens_it_by_a_state() -> None:
    book = catalogue((beat("a", sets=sets(on=True)), beat("by_state", flag("on")), beat("by_name", seen("a"))), states=(state("on"),))
    first = look(new(book), book)
    assert names(first) == ["a"]
    assert names(look(first.save, book)) == ["by_state", "by_name"]


def test_en15_scenes_nobody_read_take_up_the_room() -> None:
    book = catalogue(tuple(beat(f"b{n}") for n in range(5)))
    first = look(new(book), book)
    unread = replace(first.save, story=replace(first.save.story, unshown=first.scenes[1:]))
    assert names(look(unread, book)) == ["b3"]


def test_en16_a_light_scene_waits_for_a_night() -> None:
    book = catalogue((beat("dawn", light=True),))
    first = look(new(book), book)
    second = look(first.save, book)
    assert (names(first), names(second), names(look(second.save, book, days=1))) == ([], [], ["dawn"])


def test_en17_at_once_scenes_chain_after_the_others() -> None:
    book = catalogue((beat("two", seen("one"), at_once=True), beat("one", seen("a"), at_once=True), beat("a"), beat("b"), beat("c")))
    assert names(look(new(book), book)) == ["a", "b", "c", "one", "two"]


def test_en17_at_once_scenes_come_on_top_of_the_one_after_a_return() -> None:
    book = catalogue((beat("a"), beat("b"), beat("then", seen("a"), at_once=True)))
    assert names(look(new(book), book, days=3)) == ["a", "then"]


def test_en18_every_version_is_picked_before_the_first_line() -> None:
    lines = (line("a.1", "a", 1, sets=sets(on=True)), line("a.2on", "a", 2, flag("on")), line("a.2off", "a", 2))
    book = catalogue((beat("a"),), lines, states=(state("on"),))
    got = look(new(book), book)
    assert [said.line for said in got.scenes[0].lines] == ["a.1", "a.2off"]
    assert got.save.story.states == {"on": True}


def test_en18_says_speaks_the_value_and_is_silent_without_one() -> None:
    book = catalogue((beat("a", says=StateId("voice")),), (line("x.1", "x"), line("a.1", "a")), states=(state("voice"),))
    told = look(with_states(new(book), voice="x"), book)
    assert [said.line for said in told.scenes[0].lines] == ["x.1"]
    silent = look(new(book), book)
    assert silent.scenes[0].lines == () and "a" in silent.save.story.seen


def test_en19_a_scene_waits_for_its_speaker_whoever_it_waits_for_and_the_player() -> None:
    lines = (line("s.1", "s", who="ann"),)
    beats = (beat("s"), beat("w", waits_for=(PersonId("bob"),)), beat("p", who=(PersonId("player"),)), beat("free"))
    book = catalogue(beats, lines, (card("job"),))
    for who, left in (("ann", "s"), ("bob", "w"), ("player", "p")):
        assert names(look(new(book), book, world=World(out={who: "job"}))) == [b.id for b in beats if b.id != left]


def test_en19_only_the_version_that_would_play_counts() -> None:
    lines = (line("s.on", "s", 1, flag("on"), who="ann"), line("s.off", "s", 1, who="bob"))
    book = catalogue((beat("s"),), lines, (card("job"),), (state("on"),))
    away = World(out={"ann": "job"})
    assert names(look(new(book), book, world=away)) == ["s"]
    assert names(look(with_states(new(book), on=True), book, world=away)) == []


def test_en19_it_does_not_wait_for_its_own_card_or_one_that_needs_it() -> None:
    beats = (beat("lands", stage=("job", 1)), beat("needed"), beat("other"))
    lines = tuple(line(f"{b.id}.1", b.id, who="ann") for b in beats)
    job = card("job", 3, {2: flag("ready")})
    book = catalogue(beats, lines, (job,), (state("ready", rule=seen("needed")),))
    assert names(look(new(book), book, world=World({"job": 1}, {"ann": "job"}))) == ["lands", "needed"]
    assert names(look(new(book), book, world=World({"job": 2}, {"ann": "job"}))) == ["lands"]


def test_en20_a_build_stops_until_every_scene_on_the_stage_is_seen() -> None:
    job = card("job", 3)
    book = catalogue((beat("one", stage=("job", 1)), beat("two", stage=("job", 1)), beat("end", stage=("job", 3))), cards=(job,))
    save, world = new(book), World({"job": 1})
    def stopped(at: int) -> bool:
        return stops(book, job, at, Working(save.story, book, NothingKnown(), Since(0, 1)).facts)
    assert [stopped(n) for n in range(4)] == [False, True, False, False]
    save = look(save, book, days=10, world=world).save
    assert stopped(1), "just back plays one of the two"
    save = look(save, book, world=world).save
    assert not stopped(1)


def test_en21_moves_read_what_the_scene_set_and_go_out_as_asks() -> None:
    moves = (Move(flag("on"), A, Fraction(5), True), Move(Not(flag("on")), A, Fraction(1), True),
             Move(ALWAYS, A, Fraction(2), False, each=StateId("n"), upto=Bound.ROOM))
    again = CardId("job")
    first = beat("a", sets=sets(on=True, n=3), moves=moves, reopens=((flag("on"), again), (Not(flag("on")), CardId("no"))))
    book = catalogue((first,), cards=(card("job"),), states=(state("on"), state("n")))
    world = World(stores={A: held(3, 1)})
    got = look(new(book), book, world=world)
    assert got.scenes[0].moved == {A: 1 * ONE}
    assert world.applied == [moves[0], moves[2], Reopen(again)]


def test_en22_a_result_is_told_once_whether_or_not_its_scene_waits() -> None:
    lines = (line("job@1.1", "job@1"), line("well.1", "job=well"))
    book = catalogue((beat("c", stage=("job", 1)),), lines, (card("job", outcomes=(outcome("well"),)),))
    world = World({"job": 1})
    got = look(owe(new(book), "job", ended="well"), book, world=world)
    assert [said.line for said in got.results[0].lines] == ["job@1.1", "well.1"] and got.save.story.owed == ()
    out = World({"job": 1}, {"player": "other"})
    shy = catalogue((beat("c", stage=("job", 1), who=(PersonId("player"),)),), lines, (card("job"), card("other")))
    held_back = look(owe(new(shy), "job", ended="well"), shy, world=out)
    assert [said.line for said in held_back.results[0].lines] == ["job@1.1", "well.1"] and len(held_back.save.story.owed) == 1
    later = look(held_back.save, shy, world=world)
    assert (names(later), later.results, later.save.story.owed) == (["c"], (), ())


def test_en9_and_en1_what_has_held_once_is_kept() -> None:
    opens = Atom(Fact.STATE, "n", Op.AT_LEAST, 1)
    book = catalogue((beat("up", sets=sets(n=1, on=True)), beat("down", seen("up"), sets=sets(n=0, on=False)),
                      beat("later", both(Atom(Fact.OPENED, TWO_ID), seen("down")))),
                     states=(state("n"), state("on"), state("keeps", rule=flag("on"), fixed=opens)), second_opens=opens)
    second = look(look(new(book), book).save, book)
    assert second.save.story.fixed == {"keeps": True} and second.save.story.states[StateId("on")] is False
    assert names(look(second.save, book)) == ["later"]


def test_a_scene_is_seen_when_picked_and_dated_again_when_read() -> None:
    book = catalogue((beat("a"),))
    save = look(new(book), book).save
    scene_left = replace(save, story=replace(save.story, unshown=look(new(book), book).scenes))
    later = look(scene_left, book, days=2).save
    now = since(later.calendar)
    story = replace(later.story, unshown=scene_left.story.unshown)
    read = shown(story, book, Working(story, book, NothingKnown(), now).facts, BeatId("a"), now).story
    assert story.seen[BeatId("a")].dawn == 0 and read.seen[BeatId("a")] == now and read.unshown == ()


def test_a_scene_that_clears_starts_afresh() -> None:
    clears = (Clear(ALWAYS, BeatId("a"), (StateId("on"),)),)
    book = catalogue((beat("a", sets=sets(on=True)), beat("again", Atom(Fact.DAYS, "a", Op.AT_LEAST, 2), clears=clears)),
                     states=(state("on"),))
    got = look(look(new(book), book).save, book, days=2).save
    assert got.story.states == {} and got.story.seen[BeatId("a")].dawn == 2
