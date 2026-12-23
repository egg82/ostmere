"""Where a view's store ids come from: none is a need, and what `leaks` allows covers each place that the view has to name one."""
from dataclasses import replace
from fractions import Fraction

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import Do, Effect, Flow, On, Per
from ashfall_app.design.ids import OPENING, BeatId, EffectId, StateId
from ashfall_app.design.opening.needs import Need
from ashfall_app.design.opening.opens import Opens
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from ashfall_app.game.work import Named
from ashfall_app.story.state import Asked, Since
from tests.economy.small import rate
from tests.game.shown.leaks import leaks
from tests.game.shown.test_view_small import ASH, OIL, WOOD, begun, book, word

ENERGY = StoreId("energy")
DIG = Effect(EffectId("o_ash/dig"), On.HOURS, "hand_hours", Do.TAKE, Fraction(3), Per.ONCE, None, (Flow.TOWN,), unit="hand_hours")


def asking(made: Catalogue) -> Save:
    save = begun(made)
    return replace(save, story=replace(save.story, asked={ASH: Asked(Since(0, 1))}))


def test_a_need_that_a_scene_gives_is_not_told_among_what_it_moved() -> None:
    made = book()
    made = replace(made, needs=(Need(ENERGY),), stores=made.stores | {ENERGY})
    save = begun(made, unread=True)
    [scene] = save.story.unshown
    save = replace(save, story=replace(save.story, unshown=(replace(scene, beat=BeatId("B1"), moved={WOOD: 40, ENERGY: 10}),)))
    got = view(save, made)
    assert got.scene is not None and got.scene.moved == ((WOOD, 40),)
    assert wire_view(got).scene is not None


def test_the_store_that_an_answer_costs_may_be_named() -> None:
    made = book()
    question = made.questions[ASH]
    yes, *rest = question.answers
    pay = rate("o_ash/oil", On.STORE, "oil", 2, Per.ONCE, Do.TAKE)
    made = replace(made, questions={ASH: replace(question, answers=(replace(yes, cost=(Case(ALWAYS, (pay,)),)), *rest))})
    save = asking(made)
    got = view(save, made)
    assert (Named.STORE, OIL) in got.names and leaks(got, save, made) == []
    assert f"name store {OIL}" in leaks(got, save, book()), "with nothing that costs it, it may not"


def test_a_store_that_the_opening_has_opened_may_be_named() -> None:
    made = replace(book(), opens=Opens(stores={OIL: ALWAYS}))
    save = begun(made)
    save = replace(save, story=replace(save.story, opened=frozenset({OPENING})))
    got = view(save, made)
    assert [s.store for s in got.stores] == [OIL] and leaks(got, save, made) == []
    assert f"store {OIL}" in leaks(got, save, book()), "with no record that opens it, it may not"


def test_the_hours_that_a_change_of_answer_would_leave_owed_may_be_named() -> None:
    made = book()
    question = made.questions[ASH]
    change = replace(question.answers[0], cost=(Case(ALWAYS, (DIG,)),))
    made = replace(made, questions={ASH: replace(question, changes=(change,), until=ALWAYS)})
    made = replace(made, screens=(*made.screens, word("item", "hours")))
    save = begun(made)
    save = replace(save, story=replace(save.story, states={**save.story.states, StateId(ASH): "yes"}))
    got = view(save, made)
    assert (Named.STORE, "hours") in got.names and leaks(got, save, made) == []
    assert "name store hours" in leaks(got, save, book()), "with no answer that leaves hours owed, it may not"
