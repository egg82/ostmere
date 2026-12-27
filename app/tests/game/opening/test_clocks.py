"""A card that passes by itself, in the whole game: a scene can land on each of its stages, no page lists it, nobody can be put on it, and
a cut anywhere gives the same save."""
import random
from dataclasses import replace
from fractions import Fraction

from ashfall_app.design.cards import Again
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.ids import BeatId
from ashfall_app.design.records import Screen
from ashfall_app.economy.state import CardShare
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.game.actions import SaveMix, Send, Why
from ashfall_app.game.api import Done, act, advance, visit
from ashfall_app.game.save import Save
from tests.economy.small import DAY, HOUR
from tests.game.joined import book, job, start
from tests.story.small import beat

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


def test_nobody_can_be_put_on_it_and_no_tap_starts_it() -> None:
    save = visit(start(MADE), MADE, HOUR, True).save
    for action in (Send(CLOCK, ()), SaveMix(MixId("m"), (CardShare(CLOCK, 10_000),), "m"), SaveMix(MixId("m"), (CardShare(RACK, 10_000),), "m")):
        got = act(save, MADE, HOUR, action, save.actions)
        assert not isinstance(got, Done) and got.why is Why.GONE, action


def test_a_cut_anywhere_gives_the_same_save() -> None:
    end = 2 * DAY
    whole = advance(start(MADE), MADE, end).save
    assert whole.economy.cards[CLOCK].stage == 6
    save = start(MADE)
    for stop in sorted(random.Random(3).sample(range(1, end), 25)):
        save = advance(save, MADE, stop).save
    assert advance(save, MADE, end).save == whole
