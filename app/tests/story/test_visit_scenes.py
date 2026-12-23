"""Which scenes a visit plays and in what order (EN15 to EN17, EN20, EN22), from the requirements' words and their rulings."""
from ashfall_app.design.conditions import ALWAYS, Atom, Condition, Fact, Not, Op
from ashfall_app.design.scenes.landing import stops

from ashfall_app.game.visits import LookedIn
from tests.story.small import (
    World,
    beat,
    card,
    catalogue,
    flag,
    line,
    look,
    names,
    new,
    outcome,
    owe,
    seen,
    sets,
    sit,
    state,
    with_states,
)


class Seen:
    """Facts for `stops`: the scenes seen and the stage a card is at."""

    def __init__(self, stage: int, *beats: str) -> None:
        self.stage, self.beats = stage, beats

    def value(self, name: tuple[Fact, str]) -> bool | int:
        return self.stage if name[0] is Fact.STAGE else name[0] is Fact.SEEN and name[1] in self.beats

    def holds(self, when: Condition) -> bool:
        assert isinstance(when, Atom | Not)
        return not self.holds(when.part) if isinstance(when, Not) else bool(self.value((when.fact, when.name)))

    def busy(self, person: str) -> None:
        return None


FIVE = tuple(beat(f"w{n}") for n in range(1, 6))


def test_en15_five_waiting_give_three_then_two() -> None:
    book = catalogue(FIVE)
    first = look(new(book), book, 1)
    second = look(first.save, book)
    assert (names(first), names(second), names(look(second.save, book))) == (["w1", "w2", "w3"], ["w4", "w5"], [])


def test_en15_a_cards_scene_takes_no_place_of_the_three_and_keeps_the_storys_order() -> None:
    book = catalogue((beat("w1"), beat("w2"), beat("c", stage=("hut", 1)), beat("w3"), beat("w4")), cards=(card("hut"),))
    got = look(owe(new(book), "hut"), book, 1, World(stages={"hut": 1}))
    assert names(got) == ["w1", "w2", "c", "w3"]


def test_en15_a_scene_another_opens_waits_for_the_next_visit() -> None:
    book = catalogue((beat("a"), beat("b", seen("a"))))
    first = look(new(book), book, 1)
    assert (names(first), names(look(first.save, book))) == (["a"], ["b"])


def test_en15_a_scene_that_cannot_play_takes_no_place() -> None:
    book = catalogue(FIVE, (line("w1.1", "w1", who="ann"),))
    got = look(new(book), book, 1, World(out={"ann": "hunt"}))
    assert names(got) == ["w2", "w3", "w4"]


def test_en15_a_scene_picked_with_the_rest_plays_though_an_earlier_one_ends_its_when() -> None:
    book = catalogue((beat("a"), beat("b", Not(flag("x")))), (line("a.1", "a", sets=sets(x=True)),), states=(state("x"),))
    assert names(look(new(book), book, 1)) == ["a", "b"]


def to_read(got: LookedIn) -> list[str]:
    """What the page plays: scenes stay until they are read."""
    return [scene.beat for scene in got.save.story.unshown]


def _unread(book_beats: tuple[str, ...], held_back: str) -> list[str]:
    """`held_back` is let go only after the first visit, whose scenes nobody read."""
    book = catalogue(tuple(beat(b, flag("late") if b in held_back.split() else ALWAYS) for b in book_beats), states=(state("late"),))
    first = look(new(book), book, 1, read=False)
    return to_read(look(with_states(first.save, late=True), book, 1, read=False))


def test_311_unread_scenes_come_first_and_count_towards_the_three() -> None:
    assert _unread(("n1", "u1", "n2", "u2", "n3"), "n1 n2 n3") == ["u1", "u2", "n1"]


def test_311_three_unread_leave_room_for_no_other() -> None:
    assert _unread(("n1", "u1", "u2", "u3"), "n1") == ["u1", "u2", "u3"]


def test_311_an_unread_at_once_scene_takes_no_place() -> None:
    book = catalogue((beat("a"), beat("b", seen("a"), at_once=True), *(beat(f"n{n}", flag("late")) for n in (1, 2, 3))),
                     states=(state("late"),))
    first = look(new(book), book, 1, read=False)
    assert names(first) == ["a", "b"]
    assert to_read(look(with_states(first.save, late=True), book, 1, read=False)) == ["a", "b", "n1", "n2"]


def test_311_an_unread_scene_has_happened_only_once() -> None:
    book = catalogue((beat("a"),), (line("a.1", "a", sets=sets(n=1)),))
    first = look(new(book), book, 1, read=False)
    again = look(first.save, book, 1, read=False)
    assert (names(again), again.save.story.unshown) == ([], first.scenes)


def test_13_3_a_card_that_finishes_while_the_player_is_there_brings_its_scene_at_once() -> None:
    chain = (beat("a", stage=("hut", 1)), beat("b", seen("a"), at_once=True), *FIVE)
    book = catalogue(chain, (line("hut.r", "hut=well"),), (card("hut", 1, outcomes=(outcome("well"),)),))
    first = look(new(book), book, 1)
    built, soon = World({"hut": 1}), first.save.calendar.last_seen + 30
    got = sit(owe(first.save, "hut", 1, "well", at=soon), book, built)
    assert (got.began, names(got), [(r.after, r.lines[0].text) for r in got.results]) == (False, ["a", "b"], [("a", "hut.r")])
    after = sit(got.save, book, built)
    assert (names(after), after.results) == ([], ())


def test_13_3_what_a_return_left_waiting_stays_until_the_next_visit() -> None:
    book = catalogue((beat("a", stage=("hut", 1)), beat("b", stage=("shed", 1))), cards=(card("hut"), card("shed")))
    built = World({"hut": 1, "shed": 1})
    home = look(owe(owe(new(book), "hut", at=90_000), "shed", at=90_000), book, 5, built)
    assert (names(home), names(sit(home.save, book, built)), names(look(home.save, book, 0, built))) == (["a"], [], ["b"])


def test_en16_a_light_scene_waits_for_a_night() -> None:
    book = catalogue((beat("l", light=True),))
    first = look(new(book), book)
    assert (names(first), names(look(first.save, book, 1))) == ([], ["l"])


def test_en16_one_that_comes_true_by_day_waits_for_the_next_night() -> None:
    book = catalogue((beat("a"), beat("l", seen("a"), light=True)))
    first = look(new(book), book, 1)
    second = look(first.save, book)
    assert (names(second), names(look(second.save, book, 1))) == ([], ["l"])


def test_en16_a_speaker_out_on_the_mornings_visit_costs_the_light_scene_that_day() -> None:
    book = catalogue((beat("l", light=True),), (line("l.1", "l", who="ann"),))
    morning = look(new(book), book, 1, World(out={"ann": "hunt"}))
    noon = look(morning.save, book)
    assert (names(morning), names(noon), names(look(noon.save, book, 1))) == ([], [], ["l"])


def test_en16_light_scenes_count_towards_the_three() -> None:
    book = catalogue((beat("l1", light=True), beat("l2", light=True), beat("w1"), beat("w2")))
    assert names(look(new(book), book, 1)) == ["l1", "l2", "w1"]


def test_en17_a_chain_of_two_comes_on_top_of_the_three() -> None:
    chain = (beat("c1", seen("w1"), at_once=True), beat("c2", seen("c1"), at_once=True))
    book = catalogue((*chain, *FIVE))
    assert names(look(new(book), book, 1)) == ["w1", "w2", "w3", "c1", "c2"]


def test_en17_it_looks_again_in_story_order_after_each() -> None:
    book = catalogue((beat("early", seen("mid"), at_once=True), beat("a"), beat("mid", seen("a"), at_once=True),
                      beat("last", seen("a"), at_once=True)))
    assert names(look(new(book), book, 1)) == ["a", "mid", "early", "last"]


def test_en17_one_whose_speaker_is_out_stops_no_other() -> None:
    book = catalogue((beat("a"), beat("b", seen("a"), at_once=True), beat("c", seen("a"), at_once=True)), (line("b.1", "b", who="ann"),))
    first = look(new(book), book, 1, World(out={"ann": "hunt"}))
    assert (names(first), names(look(first.save, book))) == (["a", "c"], ["b"])


def test_en17_and_en24_a_chain_comes_on_top_of_the_one_after_a_return() -> None:
    chain = (beat("c1", seen("w1"), at_once=True), beat("c2", seen("c1"), at_once=True))
    book = catalogue((*FIVE, *chain))
    assert names(look(new(book), book, 3)) == ["w1", "c1", "c2"]


def test_en17_and_en16_a_light_one_waits_for_the_night_all_the_same() -> None:
    book = catalogue((beat("a", flag("go")), beat("b", seen("a"), light=True, at_once=True)), states=(state("go"),))
    morning = look(new(book), book, 1)
    noon = look(with_states(morning.save, go=True), book)
    assert (names(noon), names(look(noon.save, book, 1))) == (["a"], ["b"])


def test_en20_a_build_stops_until_the_scene_is_seen() -> None:
    hut = card("hut", 3)
    book = catalogue((beat("half", stage=("hut", 1)),), cards=(hut,))
    assert stops(book, hut, 1, Seen(1)) and not stops(book, hut, 1, Seen(1, "half"))
    assert not stops(book, hut, 2, Seen(2))


def test_en22_a_result_comes_after_its_cards_last_scene() -> None:
    book = catalogue((beat("mid", stage=("hut", 1)), beat("end", stage=("hut", 2)), beat("w")), (line("hut.r", "hut=well"),),
                     (card("hut", 2, outcomes=(outcome("well"),)),))
    got = look(owe(owe(new(book), "hut", 1), "hut", 2, "well"), book, 1, World(stages={"hut": 2}))
    assert names(got) == ["mid", "end", "w"]
    assert [(r.finish.stage, [x.text for x in r.lines]) for r in got.results if r.lines] == [(2, ["hut.r"])]


def test_en22_the_visit_says_which_scene_a_result_follows() -> None:
    book = catalogue((beat("a"), beat("end", stage=("hut", 1)), beat("w")), (line("hut.r", "hut=well"), line("hunt.r", "hunt=well")),
                     (card("hut", 1, outcomes=(outcome("well"),)), card("hunt", None, outcomes=(outcome("well"),))))
    got = look(owe(owe(new(book), "hut", 1, "well"), "hunt", 1, "well"), book, 1, World(stages={"hut": 1}))
    assert {r.finish.card: r.after for r in got.results} == {"hut": "end", "hunt": None}


def test_en22_and_en19_a_result_waits_with_its_scene() -> None:
    book = catalogue((beat("end", stage=("hut", 1)),), (line("end.1", "end", who="ann"), line("hut.r", "hut=well")),
                     (card("hut", 1, outcomes=(outcome("well"),)),))
    first = look(owe(new(book), "hut", 1, "well"), book, 1, World({"hut": 1}, {"ann": "hunt"}))
    second = look(first.save, book, 0, World({"hut": 1}))
    assert (names(first), first.results) == ([], ())
    assert (names(second), [r.lines[0].text for r in second.results]) == (["end"], ["hut.r"])


def test_312_a_result_whose_scene_does_not_hold_is_told_now_and_once() -> None:
    book = catalogue((beat("end", flag("x"), stage=("hut", 1)),), (line("hut.r", "hut=well"),),
                     (card("hut", 1, outcomes=(outcome("well"),)),), (state("x"),))
    built = World({"hut": 1})
    first = look(owe(new(book), "hut", 1, "well"), book, 1, built)
    assert (names(first), [r.lines[0].text for r in first.results]) == ([], ["hut.r"])
    still = look(first.save, book, 1, built)
    later = look(with_states(still.save, x=True), book, 1, built)
    assert (names(still), still.results) == ([], ())
    assert (names(later), later.results) == (["end"], ())


def test_312_its_scene_is_still_a_finished_cards_and_takes_no_place() -> None:
    book = catalogue((*FIVE, beat("end", flag("x"), stage=("hut", 1))), cards=(card("hut"),), states=(state("x"),))
    built = World({"hut": 1})
    first = look(owe(new(book), "hut"), book, 1, built)
    assert names(look(with_states(first.save, x=True), book, 1, built)) == ["w4", "w5", "end"]


def test_313_the_first_day_counts_as_one() -> None:
    def since(days: int) -> Condition:
        return Atom(Fact.VISITED, "start", Op.AT_LEAST, days)
    book = catalogue((beat("one", since(1)), beat("two", since(2)), beat("three", since(3))))
    first = look(new(book), book)
    second = look(first.save, book, 2)
    assert (names(first), names(second), names(look(second.save, book, 1))) == (["one"], ["two"], ["three"])


def test_a_repeating_scene_plays_once_each_time_its_stage_is_finished() -> None:
    book = catalogue((beat("r", stage=("hunt", 1), repeats=True),), cards=(card("hunt", None),))
    first = look(owe(new(book), "hunt"), book, 1)
    idle = look(first.save, book, 1)
    again = look(owe(idle.save, "hunt"), book, 1)
    assert (names(first), names(idle), names(again)) == (["r"], [], ["r"])
