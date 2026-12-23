"""A scene that `lands` "now": ruling 460. "Everything the scene does happens at the second it lands, page open or closed; only the
telling waits. What it gave is held back from the view until then, while the stores themselves have it." The wall's stages are done
at 5 and at 8 hours."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import ByCrew, ByParty
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Condition, Fact, Not, Op
from ashfall_app.design.effects import CardTarget, Do, Effect, On, PersonTarget, Per
from ashfall_app.design.ids import PLAYER, BeatId, PersonId
from ashfall_app.design.parts.levels import Level, Measures
from ashfall_app.design.records import Beat, Move, OnInstant
from ashfall_app.economy.stores import amount_in
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import SceneShown, Send
from ashfall_app.game.api import Done, act, advance, new_save, visit
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.show.before import before
from tests.economy.small import DAY, HOUR, rate
from tests.game.joined import book, job, start, stands
from tests.story.small import beat, both, flag, seen, sets, state

FIVE, EIGHT = 5 * HOUR, 8 * HOUR
STROLL = job("stroll", 0, doer=ByCrew(PersonTarget(PLAYER)), stages=1)
WALK = job("walk", 6, doer=ByParty((Case(ALWAYS, 1),), 1, (PLAYER,), (), ALWAYS, ()), stages=1)


def built(stage: int) -> Condition:
    return Atom(Fact.STAGE, "wall", Op.AT_LEAST, stage)


def lands(name: str, when: Condition, **more: object) -> Beat:
    return replace(beat(name, when), lands=OnInstant(), **more)


def gives(store: str, amount: int) -> tuple[Move, ...]:
    return (Move(ALWAYS, StoreId(store), Fraction(amount), False),)


def takes_all(store: str) -> tuple[Move, ...]:
    return (Move(ALWAYS, StoreId(store), Fraction(1), True, part=True),)


def has(save: Save, store: str) -> int:
    return amount_in(save.economy, StoreId(store))


def happened(save: Save) -> list[str]:
    return list(save.story.seen)


def told(save: Save, made: Catalogue, now: int, opened: bool = True) -> list[str]:
    return [scene.beat for scene in visit(save, made, now, opened).scenes]


FELL = book(beats=(lands("fell", built(1), sets=sets(low=True), moves=gives("fat", 2)),), states=(state("low"),))


def test_all_it_does_happens_at_its_second_with_the_page_closed() -> None:
    short = advance(start(FELL), FELL, FIVE - 1).save
    assert (happened(short), stands(short, "low"), has(short, "fat")) == ([], None, 0)
    there = advance(short, FELL, FIVE).save
    assert (happened(there), stands(there, "low"), has(there, "fat")) == (["fell"], True, units(2))
    assert there.story.unshown == (), "nothing is told by time alone"


@pytest.mark.parametrize("opened", [True, False])
def test_the_next_request_tells_it_once(opened: bool) -> None:
    save = visit(start(FELL), FELL, FIVE - 60, True).save
    got = visit(save, FELL, FIVE + 60, opened)
    assert [(s.beat, dict(s.moved)) for s in got.scenes] == [("fell", {"fat": units(2)})]
    assert told(got.save, FELL, FIVE + 120, opened) == [] and has(got.save, "fat") == units(2)


def test_an_open_page_is_told_one_that_no_card_brought() -> None:
    made = book(beats=(lands("dark", flag("wood_out")),))
    save = visit(start(made), made, 3 * HOUR - 60, True).save
    got = visit(save, made, 3 * HOUR + 60, False)
    assert not got.opened and [s.beat for s in got.scenes] == ["dark"]


def test_its_day_is_the_one_it_landed_on_though_it_is_read_later() -> None:
    save = visit(start(FELL), FELL, 60 * HOUR, True).save
    landed = save.story.seen[BeatId("fell")]
    read = act(save, FELL, 60 * HOUR, SceneShown(BeatId("fell")), save.actions)
    assert isinstance(read, Done) and read.save.story.unshown == ()
    assert landed.dawn < read.save.calendar.days and read.save.story.seen[BeatId("fell")] == landed


def test_they_are_told_in_the_order_they_landed_whatever_the_files() -> None:
    made = book(beats=(lands("late", built(2)), beat("waits"), lands("early", built(1))))
    assert told(start(made), made, 9 * HOUR) == ["early", "late", "waits"]


def test_one_brings_the_next_ones_condition_about_in_the_same_second() -> None:
    made = book(beats=(lands("second", flag("wood_out")), lands("first", built(1), moves=takes_all("dry_wood"))))
    save = advance(start(made, dry_wood=20), made, FIVE).save
    assert happened(save) == ["first", "second"] and told(save, made, FIVE) == ["first", "second"]


def test_a_scene_that_a_visit_tells_brings_one_into_the_same_answer() -> None:
    made = book(beats=(lands("then", seen("a")), beat("a"), beat("b")))
    assert told(start(made), made, HOUR) == ["a", "then", "b"]


def test_of_one_second_all_land_in_the_files_order_though_the_first_ends_the_others_when() -> None:
    made = book(beats=(lands("one", built(1), sets=sets(low=True)), lands("two", both(built(1), Not(flag("low"))))), states=(state("low"),))
    save = advance(start(made), made, FIVE).save
    assert happened(save) == ["one", "two"]


def test_one_whose_when_has_ended_since_is_still_told() -> None:
    made = book(beats=(lands("between", both(built(1), Not(built(2)))),))
    assert told(start(made), made, 9 * HOUR) == ["between"]


def test_a_gift_is_cut_by_the_cap_as_it_was_at_that_second() -> None:
    made = book(beats=(lands("fell", built(1), moves=gives("fat", 9)),))
    made = replace(made, effects={**made.effects, **{e.id: e for e in (rate("jar", On.CAP, "fat", 4, Per.STANDING, Do.SET),)}})
    [scene] = visit(start(made, fat=1), made, 9 * HOUR, True).scenes
    assert dict(scene.moved) == {"fat": units(3)}


def test_the_view_holds_back_what_it_did_until_it_is_read() -> None:
    save = visit(start(FELL), FELL, 6 * HOUR, True).save
    was, _ = before(save, FELL, Seam())
    assert (has(was, "fat"), stands(was, "low"), happened(was)) == (0, None, [])
    read = act(save, FELL, 6 * HOUR, SceneShown(BeatId("fell")), save.actions)
    assert isinstance(read, Done)
    now, _ = before(read.save, FELL, Seam())
    assert (has(now, "fat"), stands(now, "low")) == (units(2), True)


def test_what_it_took_is_never_shown_back_past_the_cap() -> None:
    made = book(beats=(lands("fell", built(1), moves=takes_all("ore")),))
    made = replace(made, effects={**made.effects, **{e.id: e for e in (rate("bin", On.CAP, "ore", 6, Per.STANDING, Do.SET),)}})
    save = visit(start(made, ore=6), made, 30 * HOUR, True).save
    assert has(save, "ore") == units(6) and save.story.unshown[0].moved[StoreId("ore")] < 0
    assert has(before(save, made, Seam())[0], "ore") == units(6)


def test_with_somebody_it_needs_away_only_the_telling_waits() -> None:
    made = book(WALK, beats=(lands("fell", built(1), who=(PLAYER,), moves=gives("fat", 2)), lands("alone", built(1), who=(PersonId("ann"),))))
    save = visit(start(made), made, HOUR, True).save
    sent = act(save, made, HOUR, Send(CardId("walk"), (PLAYER,)), save.actions)
    assert isinstance(sent, Done)
    out = visit(sent.save, made, 6 * HOUR, True)
    assert ([s.beat for s in out.scenes], has(out.save, "fat")) == (["alone"], units(2))
    assert has(before(out.save, made, Seam())[0], "fat") == 0
    assert told(out.save, made, 12 * HOUR, False) == ["fell"]


def test_it_takes_no_room_from_the_three_that_wait() -> None:
    made = book(beats=(lands("l1", built(1)), lands("l2", built(2)), *(beat(f"w{n}") for n in range(6))))
    got = visit(start(made), made, 9 * HOUR, True)
    assert [s.beat for s in got.scenes] == ["l1", "l2", "w0", "w1", "w2"]
    assert told(got.save, made, 11 * HOUR) == [], "three are unread"
    unread = replace(got.save, story=replace(got.save.story, unshown=got.scenes[:2]))
    assert told(unread, made, 11 * HOUR) == ["w3", "w4", "w5"]


def test_the_answer_to_a_tap_has_the_scene_it_brings() -> None:
    made = book(STROLL, beats=(lands("met", Atom(Fact.DONE, "stroll")),))
    save = visit(start(made), made, HOUR, True).save
    got = act(save, made, HOUR, Send(CardId("stroll"), ()), save.actions)
    assert isinstance(got, Done) and [s.beat for s in got.scenes] == ["met"]


def test_the_answer_to_a_tap_that_finishes_nothing_has_it_too() -> None:
    made = book(WALK, beats=(lands("gone", Atom(Fact.PARTY, "walk", Op.AT_LEAST, 1), who=(PersonId("ann"),)),))
    save = visit(start(made), made, HOUR, True).save
    got = act(save, made, HOUR, Send(CardId("walk"), (PLAYER,)), save.actions)
    assert isinstance(got, Done) and [s.beat for s in got.scenes] == ["gone"]


def test_one_that_lands_as_a_stretch_drops_what_waits_isnt_dropped() -> None:
    made = book(beats=(lands("last", built(1)), beat("waits", built(1))))
    one, two = made.stretches
    made = replace(made, stretches=(one, replace(two, opens=built(1), drops_waiting=True)))
    save = advance(start(made), made, FIVE).save
    assert (happened(save), save.story.dropped) == (["last"], {"waits"}) and told(save, made, 6 * HOUR) == ["last"]


@pytest.mark.parametrize("cuts", [(FIVE,), (FIVE - 1, FIVE + 1), (HOUR, FIVE, EIGHT)])
def test_cutting_the_span_anywhere_gives_the_same_save(cuts: tuple[int, ...]) -> None:
    made = book(beats=(lands("one", built(1), moves=takes_all("dry_wood")), lands("two", flag("wood_out"), moves=gives("ore", 3)),
                       lands("three", built(2), moves=gives("fat", 1))))
    whole = save = start(made, dry_wood=20)
    for cut in cuts:
        save = advance(save, made, cut).save
    assert advance(save, made, 30 * HOUR).save == advance(whole, made, 30 * HOUR).save


LEAN = replace(state("lean"), measured=True, level=Level(Measures.STORE, "fat", True, Fraction(1), None))
LEAN_NOW = Atom(Fact.STATE, "lean")


def with_rates(made: Catalogue, *rates: Effect) -> Catalogue:
    return replace(made, effects={**made.effects, **{r.id: r for r in rates}}, digest="gifts")


def test_a_store_that_starts_with_something_was_never_empty_to_a_scene() -> None:
    made = with_rates(book(beats=(lands("hungry", LEAN_NOW),), states=(LEAN,)), rate("larder", On.STORE, "fat", 5, Per.ONCE, Do.SET))
    save = visit(new_save(made, 7, DAY), made, 0, True).save
    assert (has(save, "fat"), happened(save)) == (units(5), [])


@pytest.mark.parametrize(("pays", "lands_at"), [(5, []), (1, ["hungry"])])
def test_what_a_finished_card_brings_comes_before_the_scenes_of_its_instant(pays: int, lands_at: list[str]) -> None:
    brings = replace(rate("meal", On.STORE, "fat", pays, Per.EACH), each=(CardTarget(CardId("stroll")),))
    made = with_rates(book(STROLL, beats=(lands("hungry", both(Atom(Fact.DONE, "stroll"), LEAN_NOW)),), states=(LEAN,)), brings)
    save = act(start(made), made, 0, Send(CardId("stroll"), ()), 0)
    assert isinstance(save, Done)
    assert happened(advance(save.save, made, FIVE).save) == lands_at
