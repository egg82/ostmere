"""The scenes dropped as a stretch that `drops_waiting` opens (ruling 340), from the ruling's words."""
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Condition, Fact
from ashfall_app.design.cards import Card, Mark
from ashfall_app.design.evaluate import reads
from ashfall_app.design.ids import BeatId
from ashfall_app.design.records import Beat, Line, OnStage, StateDef
from ashfall_app.design.scenes.landing import stops
from ashfall_app.economy.live import LiveFacts
from ashfall_app.economy.plan import plan_of
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.save import Save
from ashfall_app.game.visits import facts_of, settled
from tests.story.small import (
    TWO_ID,
    World,
    beat,
    both,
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
    state,
    with_states,
)
from tests.story.test_story_real import at

OWN = beat("own", Atom(Fact.OPENED, TWO_ID), stretch=TWO_ID)
DIG = card("dig", 2)


def dropping(*beats: Beat, cards: tuple[Card, ...] = (), lines: tuple[Line, ...] = (), states: tuple[StateDef, ...] = (), drops: bool = True) -> Catalogue:
    """The second stretch opens at `go`, and drops what waits."""
    book = catalogue((*beats, OWN), lines, cards, states, second_opens=flag("go"))
    first, second = book.stretches
    return replace(book, stretches=(first, replace(second, drops_waiting=drops)))


def gone(save: Save) -> Save:
    return with_states(save, go=True)


def waits(save: Save, book: Catalogue, name: str) -> tuple[object, object]:
    """`waits:` as the story reads it and as the economy does."""
    facts = facts_of(save, book, World().seam())
    return facts.value((Fact.WAITS, name)), LiveFacts(plan_of(book), facts).value((Fact.WAITS, name))


def test_340_a_waiting_scene_never_plays_even_when_its_when_ends_and_holds_again() -> None:
    book = dropping(beat("old", flag("w")))
    first = look(gone(with_states(new(book), w=True)), book)
    off = look(with_states(first.save, w=False), book, 1)
    on = look(with_states(off.save, w=True), book, 1)
    assert (names(first), names(off), names(on)) == (["own"], [], [])
    assert "old" not in on.save.story.seen


def test_340_a_stretch_that_doesnt_say_so_drops_nothing() -> None:
    book = dropping(beat("old"), drops=False)
    assert names(look(gone(new(book)), book)) == ["old", "own"]


def test_340_waits_is_false_for_a_dropped_scene_to_the_story_and_the_economy() -> None:
    book = dropping(beat("old"), beat("asks", Atom(Fact.WAITS, "old"), stretch=TWO_ID))
    assert waits(new(book), book, "old") == (True, True)
    first = look(gone(new(book)), book)
    assert names(first) == ["own"]
    assert waits(first.save, book, "old") == (False, False)


def test_340_a_scene_that_repeats_plays_the_next_time_its_when_comes_to_hold() -> None:
    book = dropping(beat("again", flag("w"), repeats=True))
    first = look(gone(with_states(new(book), w=True)), book)
    held = look(first.save, book, 1)
    assert (names(first), names(held), waits(held.save, book, "again")) == (["own"], [], (False, False))
    off = look(with_states(held.save, w=False), book, 1)
    back = with_states(off.save, w=True)
    assert waits(back, book, "again") == (True, True)
    assert names(look(back, book, 1)) == ["again"]


def test_340_a_scene_that_comes_true_later_still_plays() -> None:
    book = dropping(beat("late", flag("w")))
    first = look(gone(new(book)), book)
    assert names(look(with_states(first.save, w=True), book, 1)) == ["late"]


def test_340_a_scene_a_hush_holds_back_is_dropped_too() -> None:
    fog = replace(state("fog"), hushes=TWO_ID)
    book = dropping(beat("old"), states=(fog,))
    first = look(gone(with_states(new(book), fog=True)), book)
    assert names(look(with_states(first.save, fog=False), book, 1)) == []


def test_340_a_scene_picked_before_the_stretch_opened_in_the_same_visit_is_dropped() -> None:
    book = dropping(beat("opener"), beat("next"), lines=(line("opener.1", "opener", sets=sets(go=True)),))
    first = look(new(book), book)
    assert (names(first), names(look(first.save, book, 1))) == (["opener"], ["own"])


def test_340_the_scene_that_opens_the_stretch_is_not_waiting() -> None:
    book = dropping(beat("opener", repeats=True), lines=(line("opener.1", "opener", sets=sets(go=True)),))
    first = look(new(book), book)
    assert names(look(first.save, book, 1)) == ["opener", "own"]


def test_340_a_dropped_scene_never_plays_at_once_and_takes_no_room_in_a_visit() -> None:
    old = (beat(f"old{n}", flag("w")) for n in range(3))
    book = dropping(*old, beat("now", flag("w"), at_once=True), beat("late", flag("x")))
    first = look(gone(with_states(new(book), w=True)), book)
    assert names(look(with_states(first.save, x=True), book, 1)) == ["late"]


def job() -> Beat:
    return beat("job", stage=("dig", 1))


def built(book: Catalogue, world: World) -> list[str]:
    """What plays on the visit that opens the stretch, with the card's first stage done and its scene not told yet."""
    world.stages["dig"] = 1
    return names(look(gone(new(book)), book, world=world))


def test_340_a_scene_on_a_stage_of_a_card_on_screen_is_not_dropped() -> None:
    assert built(dropping(job(), cards=(DIG,)), World()) == ["job", "own"]


def test_340_a_card_that_isnt_on_screen_keeps_nothing() -> None:
    shut = replace(DIG, when=flag("never"))
    assert built(dropping(job(), cards=(shut,)), World()) == ["own"]


def test_340_a_card_somebody_is_out_on_is_still_on_screen() -> None:
    shut = replace(DIG, when=flag("never"))
    assert built(dropping(job(), cards=(shut,)), World(values={(Fact.SENT, "dig"): frozenset({"ann"})})) == ["job", "own"]


def test_340_a_card_another_has_taken_over_isnt_on_screen() -> None:
    newer = replace(card("newer"), takes_over=((ALWAYS, CardId("dig")),))
    assert built(dropping(job(), cards=(DIG, newer)), World()) == ["own"]


def test_380_a_scene_whose_stage_isnt_done_yet_isnt_waiting() -> None:
    """Whether its card is on screen or opens later."""
    world, book = World(), dropping(job(), cards=(replace(DIG, when=flag("later")),))
    first = look(gone(new(book)), book, world=world)
    world.stages["dig"] = 1
    assert (names(first), names(look(first.save, book, 1, world=world))) == (["own"], ["job"])


def test_380_a_scene_that_repeats_waits_only_for_a_stage_not_yet_told() -> None:
    book = dropping(replace(job(), repeats=True), cards=(replace(DIG, when=flag("never")),))
    world = World(stages={"dig": 1})
    first = look(gone(new(book)), book, world=world)
    assert (names(first), names(look(owe(first.save, "dig"), book, 1, world=world))) == (["own"], ["job"])


def test_380_a_scene_kept_for_another_card_plays_though_its_own_is_finished() -> None:
    needs_it = card("other", 2, needs={2: seen("job")})
    world = World(stages={"dig": 1}, values={(Fact.DONE, "dig"): True})
    assert names(look(gone(new(book := dropping(job(), cards=(card("dig"), needs_it)))), book, world=world)) == ["job", "own"]


def test_340_a_finished_card_is_off_screen_and_its_result_is_told() -> None:
    book = dropping(job(), cards=(card("dig"),), lines=(line("r", "dig@1"),))
    world = World(stages={"dig": 1}, values={(Fact.DONE, "dig"): True})
    got = look(owe(gone(new(book)), "dig"), book, world=world)
    assert (names(got), [said.line for r in got.results for said in r.lines]) == (["own"], ["r"])
    assert got.save.story.owed == ()


def test_340_a_build_does_not_stop_at_a_mark_whose_scene_was_dropped() -> None:
    book = dropping(job(), cards=(replace(DIG, when=flag("never")),))
    seam = World(stages={"dig": 1}).seam()
    before, after = new(book), settled(gone(new(book)), book, seam)
    at_mark = [stops(book, DIG, 1, facts_of(save, book, seam)) for save in (before, after)]
    assert at_mark == [True, False]


def needing(what: Condition, **more: object) -> Card:
    """A card whose second stage needs `what`."""
    return replace(card("dig", 2, needs={2: what}), **more)


def first_heard(*cards: Card, states: tuple[StateDef, ...] = (), world: World | None = None) -> list[str]:
    """What plays on the visit that opens the stretch, with `old` waiting."""
    book = dropping(beat("old"), cards=cards, states=states)
    return names(look(gone(new(book)), book, world=world))


THROUGH_ONE = (state("near", rule=seen("old")),)
THROUGH_TWO = (state("far", rule=flag("near")), *THROUGH_ONE)


def test_378_a_scene_that_a_card_on_screen_needs_is_not_dropped() -> None:
    assert first_heard(needing(seen("old"))) == ["old", "own"]


def test_378_a_need_read_through_a_states_rule_keeps_the_scene() -> None:
    assert first_heard(needing(flag("near")), states=THROUGH_ONE) == ["old", "own"]


def test_378_a_need_read_through_a_state_that_reads_a_state_keeps_the_scene() -> None:
    assert first_heard(needing(both(flag("x"), flag("far"))), states=THROUGH_TWO) == ["old", "own"]


def test_378_a_card_that_isnt_open_needs_nothing() -> None:
    assert first_heard(needing(seen("old"), when=flag("never"))) == ["own"]


def test_378_a_card_somebody_is_out_on_still_needs_its_scene() -> None:
    out = World(values={(Fact.SENT, "dig"): frozenset({"ann"})})
    assert first_heard(needing(seen("old"), when=flag("never")), world=out) == ["old", "own"]


def test_378_a_finished_card_needs_nothing() -> None:
    assert first_heard(needing(seen("old")), world=World(values={(Fact.DONE, "dig"): True})) == ["own"]


def test_378_a_card_another_has_taken_over_needs_nothing() -> None:
    newer = replace(card("newer"), takes_over=((ALWAYS, CardId("dig")),))
    assert first_heard(needing(seen("old")), newer) == ["own"]


def test_378_only_what_a_card_needs_keeps_a_scene() -> None:
    reads_it = flag("near")
    other = needing(flag("x"), odds_known=reads_it, marks=(Mark(reads_it, {}),),
                    outcomes=(replace(outcome("won"), when=reads_it),))
    assert first_heard(other, states=THROUGH_ONE) == ["own"]


def test_378_states_that_read_each_other_dont_hang_the_opening() -> None:
    round_about = (state("near", rule=both(flag("far"), seen("old"))), state("far", rule=flag("near")))
    assert first_heard(needing(flag("far")), states=round_about) == ["old", "own"]


def named_as_seen(made: Catalogue, when: Condition) -> set[str]:
    """The scenes `when` reads as seen, by name or through states' rules. The test's own walk."""
    found, states, todo = set[str](), set[str](), list(reads(when))
    while todo:
        fact, name = todo.pop()
        if fact is Fact.SEEN:
            found.add(name)
        elif fact is Fact.STATE and name not in states:
            states.add(name)
            todo += [n for case in made.rules.get(name, ()) for n in reads(case.when)]
    return found


def opening_the_last(made: Catalogue, world: World) -> tuple[set[BeatId], set[BeatId], set[BeatId], Save]:
    """What waited before the dropping stretch opened and what waits after, what the cards then on screen need, and that save."""
    last = next(s for s in made.stretches if s.drops_waiting)
    save = at(made, last.order)
    save = replace(save, story=replace(save.story, opened=save.story.opened - {last.id}, seen={}))
    early = [b.id for s in made.stretches if s.order < last.order for b in made.beats.values() if b.stretch == s.id]

    def waiting(of: Save) -> set[BeatId]:
        facts = facts_of(of, made, world.seam())
        return {b for b in early if facts.value((Fact.WAITS, b))}

    opened = settled(with_states(save, o_go_on="on"), made, world.seam())
    assert last.id in opened.story.opened
    facts = facts_of(opened, made, world.seam())
    on_screen = [c for c in made.cards.values()
                 if not facts.value((Fact.DONE, c.id)) and not any(facts.holds(w) for w in made.taken_by.get(c.id, ()))
                 and (facts.value((Fact.SENT, c.id)) or facts.holds(c.when))]
    needed = {BeatId(b) for c in on_screen for when in c.needs.values() for b in named_as_seen(made, when)}
    return waiting(save), waiting(opened), needed, opened


def test_340_on_the_real_sheets_the_last_stretch_drops_what_waits(made: Catalogue) -> None:
    before, left, needed, opened = opening_the_last(made, World())
    assert len(before) > 20 > sum(not isinstance(made.beats[b].lands, OnStage) for b in left)
    assert all(isinstance(made.beats[b].lands, OnStage) or b in needed for b in left)
    assert not set(names(look(opened, made, 1))) & (before - left)


def test_378_on_the_real_sheets_what_a_card_on_screen_needs_is_kept(made: Catalogue) -> None:
    """With somebody out on every card that needs anything, so that each is on screen."""
    out = World(values={(Fact.SENT, c.id): frozenset({"ann"}) for c in made.cards.values() if c.needs})
    before, left, needed, _ = opening_the_last(made, out)
    assert before & needed
    assert before & needed <= left
    assert all(isinstance(made.beats[b].lands, OnStage) or b in needed for b in left)
    assert before - left
