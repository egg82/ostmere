"""Where a view's store ids come from: none is a need, and what `leaks` allows covers each place that the view has to name one."""
from dataclasses import replace
from fractions import Fraction

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.effects import Do, Effect, Flow, On, Per
from ashfall_app.design.ids import BeatId, EffectId
from ashfall_app.design.opening.needs import Need
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.game.api import view
from tests.game.shown.test_view_small import WOOD, begun, book

ENERGY = StoreId("energy")
DIG = Effect(EffectId("o_ash/dig"), On.HOURS, "hand_hours", Do.TAKE, Fraction(3), Per.ONCE, None, (Flow.TOWN,), unit="hand_hours")


def test_a_need_that_a_scene_gives_is_not_told_among_what_it_moved() -> None:
    made = book()
    made = replace(made, needs=(Need(ENERGY),), stores=made.stores | {ENERGY})
    save = begun(made, unread=True)
    [scene] = save.story.unshown
    save = replace(save, story=replace(save.story, unshown=(replace(scene, beat=BeatId("B1"), moved={WOOD: 40, ENERGY: 10}),)))
    got = view(save, made)
    assert got.scene is not None and got.scene.moved == ((WOOD, 40),)
    assert wire_view(got).scene is not None
