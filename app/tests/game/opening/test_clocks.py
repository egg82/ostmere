"""A card that passes by itself, in the whole game: a scene can land on each of its stages, no page lists it, nobody can be put on it, and
a cut anywhere gives the same save."""
import random
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.cards import Again, Mark
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.ids import BeatId
from ashfall_app.design.records import Screen
from ashfall_app.economy.state import CardShare, QueuedTap
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.game.actions import SaveMix, Send, Why
from ashfall_app.game.api import Done, act, advance, view, visit
from ashfall_app.game.save import Save
from ashfall_app.story.state import Result
from tests.economy.small import DAY, HOUR
from tests.game.joined import book, job, stands, start
from tests.story.small import beat, sets

CLOCK, RACK = CardId("clock"), CardId("rack")
MADE = replace(
    book(job("clock", 7, passes=True, stages=6),
         replace(job("rack", 0, passes=True, stages=None, again=Again.TAP, brings={StoreId("fat"): Fraction(1)}), work_hh=(Case(ALWAYS, Fraction(1, 80)),)),
         beats=(beat("first", stage=("clock", 1)), beat("third", stage=("clock", 3)))),
    screens=(Screen("pages", "town", ALWAYS, {"name": "the town"}),))


def scenes(save: Save, now: int) -> list[BeatId]:
    return [scene.beat for scene in visit(save, MADE, now, False).scenes]


def test_a_scene_lands_on_its_stage_at_that_second_with_the_page_open() -> None:
    save = visit(start(MADE), MADE, 7 * HOUR - 1, True).save
    assert scenes(save, 7 * HOUR - 1) == [] and scenes(save, 7 * HOUR) == [BeatId("first")]


def test_the_page_lists_it_neither_under_way_nor_done() -> None:
    save = visit(start(MADE), MADE, HOUR, True).save
    assert save.economy.cards[CLOCK].work is not None
    shown = {card.card for card in view(save, MADE).cards}
    assert CLOCK not in shown and {CardId("wall"), RACK} <= shown
    later = visit(save, MADE, 15 * HOUR, True).save
    assert CLOCK in {e.result.finish.card for e in later.page.last.ended if isinstance(e.result, Result)}
    assert CLOCK not in {e.card for e in view(later, MADE).ended}


def test_nobody_can_be_put_on_it_and_no_tap_starts_it() -> None:
    save = visit(start(MADE), MADE, HOUR, True).save
    for action in (Send(CLOCK, ()), SaveMix(MixId("m"), (CardShare(CLOCK, 10_000),), "m"), SaveMix(MixId("m"), (CardShare(RACK, 10_000),), "m")):
        got = act(save, MADE, HOUR, action, save.actions)
        assert not isinstance(got, Done) and got.why is Why.GONE, action


def test_a_tapped_one_is_listed_and_runs_beside_everything_else_once_for_each_tap() -> None:
    save = visit(start(MADE), MADE, HOUR, True).save
    for n in range(1, 3):
        now = HOUR + 100 * n
        got = act(save, MADE, now, Send(RACK, ()), save.actions)
        assert isinstance(got, Done)
        twice = act(got.save, MADE, now + 1, Send(RACK, ()), got.save.actions)
        assert isinstance(twice, Done) and twice.save.economy.orders.queue == (QueuedTap(RACK, times=2, began=2 * (n - 1), taps=2),)
        save = advance(twice.save, MADE, now + 99).save
        assert (save.economy.cards[RACK].stage, save.economy.orders.queue) == (2 * n, ())


def test_a_cut_anywhere_gives_the_same_save() -> None:
    end = 2 * DAY
    whole = advance(start(MADE), MADE, end).save
    assert whole.economy.cards[CLOCK].stage == 6
    save = start(MADE)
    for stop in sorted(random.Random(3).sample(range(1, end), 25)):
        save = advance(save, MADE, stop).save
    assert advance(save, MADE, end).save == whole


def test_one_with_stages_is_listed_until_its_last_and_marks_only_then() -> None:
    thrice = replace(MADE.cards[RACK], stages=3, marks=(Mark(ALWAYS, sets(built=True)),))
    made = replace(MADE, cards={**MADE.cards, RACK: thrice})
    save = visit(start(made), made, HOUR, True).save
    for n in range(1, 4):
        assert not stands(save, "built") and RACK in {card.card for card in view(save, made).cards}
        got = act(save, made, HOUR + 100 * n, Send(RACK, ()), save.actions)
        assert isinstance(got, Done)
        save = visit(got.save, made, HOUR + 100 * n + 99, True).save
        assert save.economy.cards[RACK].stage == n
    assert stands(save, "built") and RACK not in {card.card for card in view(save, made).cards}
    over = act(save, made, HOUR + 500, Send(RACK, ()), save.actions)
    assert not isinstance(over, Done) and over.why is Why.GONE
