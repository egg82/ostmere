"""The countdown to the next new thing: the earliest scene that comes with time alone, or at a level that a store or a need gets to by
itself at today's pace. The page is told when, and which of two wordings, and no more."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Card, Standing
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Condition, Fact, Not, Op
from ashfall_app.design.effects import On
from ashfall_app.design.ids import OPENING, BeatId
from ashfall_app.design.parts.levels import Level, Measures
from ashfall_app.design.records import OnInstant, OnVisit, Screen
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import RATE_SCALE, units
from ashfall_app.game.api import new_save, view, visit
from ashfall_app.game.calendar import next_dawn
from ashfall_app.game.save import Save
from ashfall_app.game.told import ComingView
from tests.economy.small import DAY, HOUR, rate
from tests.game.joined import book, job, start, with_mix
from tests.game.opening.player import catalogue
from tests.game.shown.leaks import leaks
from tests.story.small import beat, both, flag, state

ORE, WOOD = StoreId("ore"), StoreId("dry_wood")


def level(of: StoreId, at_most: bool, at: int) -> Level:
    return Level(Measures.STORE, of, at_most, Fraction(at), None)


def small(levels: Mapping[str, Level] | None = None, *cards: Card, **whens: Condition) -> Catalogue:
    """The ore grows by one an hour and the wood shrinks by one, and nothing else takes any."""
    made = book(*cards, beats=tuple(beat(name, when, lands=OnInstant()) for name, when in whens.items()),
                states=(state("never"), *(replace(state(s), measured=True, level=of) for s, of in (levels or {}).items())))
    first, second = made.stretches
    return replace(made, cards={c: x for c, x in made.cards.items() if c not in ("wall", "path")}, stretches=(replace(first, id=OPENING), second), screens=(Screen("pages", "town", ALWAYS, {"name": "the town"}),))


def on_first_day(made: Catalogue, wood: int = 100, **stores: int) -> Save:
    """The second stretch opens once the wood is out, so there is plenty."""
    save = start(made, **stores)
    save = replace(save, economy=replace(save.economy, stores={**save.economy.stores, WOOD: put(units(wood), 0)}))
    save = visit(save, made, 0, True).save
    assert save.story.opened == {OPENING}
    return save


def coming(save: Save, made: Catalogue) -> ComingView | None:
    got = view(save, made)
    assert leaks(got, save, made) == []
    return got.coming


def test_a_new_save_counts_to_the_first_two_things_that_come_by_themselves() -> None:
    """Main's recording has them at 420 and 452 seconds."""
    made = catalogue()[0]
    save = visit(new_save(made, 7, DAY), made, 0, True).save
    assert coming(save, made) == ComingView(420, False)
    save = visit(save, made, 419, True).save
    assert coming(save, made) == ComingView(420, False)
    save = visit(save, made, 420, True).save
    assert BeatId("t_hungry") in save.story.seen
    after = coming(save, made)
    assert after == ComingView(452, False)
    assert BeatId("t_tired") in visit(save, made, 452, True).save.story.seen


def test_a_scene_at_a_stage_that_passes_by_itself_counts_down_by_the_clock() -> None:
    made = small(None, job("clock", 7, passes=True, stages=6), third=Atom(Fact.STAGE, "clock", Op.AT_LEAST, 3))
    save = on_first_day(made)
    assert coming(save, made) == ComingView(21 * HOUR, False)
    assert coming(visit(save, made, 15 * HOUR, True).save, made) == ComingView(21 * HOUR, False)
    assert coming(visit(save, made, 21 * HOUR, True).save, made) is None


def test_a_day_off_is_the_other_wording() -> None:
    made = small(None, job("clock", 13, passes=True, stages=6), second=Atom(Fact.STAGE, "clock", Op.AT_LEAST, 2))
    save = on_first_day(made)
    assert coming(save, made) == ComingView(26 * HOUR, True)
    assert coming(visit(save, made, 3 * HOUR, True).save, made) == ComingView(26 * HOUR, False)


def test_a_scene_at_a_level_moves_with_the_pace_of_its_store() -> None:
    made = small({"rich": level(ORE, False, 10)}, rich_now=flag("rich"))
    faster = replace(made, effects={**made.effects, (more := rate("dig_more", On.STORE, "ore", 1)).id: more})
    save = on_first_day(made, ore=4)
    assert coming(save, made) == ComingView(6 * HOUR, False)
    later = visit(save, made, 2 * HOUR, True).save
    assert coming(later, made) == ComingView(6 * HOUR, False), "at the same pace it is the same second"
    assert coming(later, faster) == ComingView(4 * HOUR, False)


def test_a_level_over_the_stores_cap_never_comes() -> None:
    """A store opens with room for 36."""
    at_cap, over = (small({"rich": level(ORE, False, n)}, rich_now=flag("rich")) for n in (36, 37))
    assert coming(on_first_day(at_cap, ore=30), at_cap) == ComingView(6 * HOUR, False)
    assert coming(on_first_day(over, ore=30), over) is None


def test_a_scene_can_wait_for_a_level_to_end() -> None:
    made = small({"plenty": level(WOOD, False, 4)}, thin=Not(flag("plenty")))
    got = coming(on_first_day(made, wood=9), made)
    assert got is not None and 5 * HOUR <= got.at <= 5 * HOUR + 1


def test_what_the_players_own_hands_bring_does_not_come_by_itself() -> None:
    dig = replace(job("scrape", 0, stages=None), standing=Standing(((ORE, Fraction(5)),), (), None, None, None))
    made = replace(small({"rich": level(ORE, False, 10)}, dig, rich_now=flag("rich")), people={})   # nobody but the player
    save = on_first_day(made, ore=4)
    busy = with_mix(save, "m", scrape=10_000)
    ore = next(s for s in view(busy, replace(made, opens=replace(made.opens, stores={ORE: ALWAYS}))).stores if s.store == ORE)
    assert ore.now and ore.now.rate == 6 * RATE_SCALE, "with the hands on it the store would be there in one hour"
    assert coming(busy, made) == ComingView(6 * HOUR, False)


def test_the_earliest_is_counted_and_a_scene_that_needs_both_waits_for_the_later() -> None:
    levels = {"rich": level(ORE, False, 10), "bare": level(WOOD, True, 1)}
    save = on_first_day(both_ := small(levels, together=both(flag("rich"), flag("bare"))), wood=9, ore=4)
    assert coming(save, both_) == ComingView(8 * HOUR, False)
    apart = small(levels, one=flag("rich"), two=flag("bare"))
    assert coming(on_first_day(apart, wood=9, ore=4), apart) == ComingView(6 * HOUR, False)


@pytest.mark.parametrize("why, levels, when", [
    ("it waits for the player too", {"rich": level(ORE, False, 10)}, both(flag("rich"), flag("never"))),
    ("the store goes the other way", {"rich": level(WOOD, False, 10)}, flag("rich")),
    ("nothing moves", {"rich": level(StoreId("stone"), False, 10)}, flag("rich"))])
def test_there_is_none_while_nothing_is_known_to_come(why: str, levels: dict[str, Level], when: Condition) -> None:
    made = small(levels, waits=when)
    assert coming(on_first_day(made, ore=4), made) is None, why


def test_a_scene_with_nothing_to_say_is_no_new_thing() -> None:
    made = small({"rich": level(ORE, False, 10)}, rich_now=flag("rich"))
    silent = replace(made, lines={at: tuple(replace(x, text="") for x in xs) if at == "rich_now" else xs for at, xs in made.lines.items()})
    assert coming(on_first_day(silent, ore=4), silent) is None


def test_after_the_opening_it_is_the_next_dawn_and_only_while_a_scene_waits_for_nothing_else() -> None:
    def after(when: Condition, lands: OnVisit | OnInstant) -> ComingView | None:
        made = small({"rich": level(ORE, False, 10)}, rich_now=flag("rich"))
        made = replace(made, beats={**made.beats, BeatId("rich_now"): replace(made.beats[BeatId("rich_now")], when=when, lands=lands)})
        save = on_first_day(made, ore=4)
        return coming(replace(save, story=replace(save.story, opened=save.story.opened | {made.stretches[1].id})), made)

    morning = after(ALWAYS, OnVisit(light=True))
    assert morning is not None and (morning.at, morning.later) == (next_dawn(start(small()).calendar), False)
    assert [after(flag("never"), OnVisit(light=True)), after(flag("rich"), OnInstant())] == [None, None]
