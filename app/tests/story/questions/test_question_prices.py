"""EN32 and EN33 with the real economy behind them: the price on the page is what is taken."""
from collections import Counter
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case, Fact, Name, Value
from ashfall_app.design.effects import Do, On, Per, StateTarget, StoreTarget
from ashfall_app.design.ids import StateId
from ashfall_app.design.scenes.moves import Held
from ashfall_app.economy import changes
from ashfall_app.economy.loop import Loop
from ashfall_app.economy.steps import apply, price
from ashfall_app.economy.stores import amount_in
from ashfall_app.engine.core.ids import AnswerId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import GiveAnswer, Refusal, Why
from ashfall_app.game.answers import Given, give
from ashfall_app.game.known import Seam
from tests.economy.small import OPEN, rate, small
from tests.economy.towns import facts_of, holding
from tests.story.questions.blind import ASK, answer, ask, book_of, takes, visits


def test_the_price_shown_is_what_apply_takes() -> None:
    made = small(counts=("mouths",))
    each = replace(rate("each", On.STORE, "stew", "1/3", Per.EACH, Do.TAKE), each=(StateTarget(StateId("mouths")),))
    cost = (each, rate("more", On.STORE, "stew", "2/7", Per.ONCE, Do.TAKE), rate("wood", On.STORE, "wood", 5, Per.ONCE, Do.TAKE),
            rate("hours", On.HOURS, "wood", 9, Per.ONCE, Do.TAKE), rate("got", On.STORE, "iron", 2, Per.ONCE, Do.ADD))
    known: dict[Name, Value] = {**OPEN, (Fact.STATE, "mouths"): 4}
    facts, before = facts_of(made, known), holding(stew=50, wood=50)
    shown = price(before, made, facts, cost)
    after = apply(before, made, facts, cost).economy
    assert shown == {s: amount_in(before, StoreId(s)) - amount_in(after, StoreId(s)) for s in ("stew", "wood")}
    assert (shown[StoreId("wood")], shown[StoreId("stew")]) == (units(5), int(units(1) * 4 / 3) + int(units(1) * 2 / 7))


def test_a_store_has_what_is_there_and_the_room_left() -> None:
    made = small(rate("cap", On.CAP, "wood", 9, Per.STANDING, Do.SET))
    known = Seam().known(holding(wood=4), made)
    assert known.store(StoreId("wood"), facts_of(made, OPEN)) == Held(units(4), units(5))


def test_an_answer_one_short_is_refused_and_one_that_can_be_paid_for_is_taken_whole() -> None:
    book = book_of(ask(answers=(answer("yes", (Case(ALWAYS, (*takes("wood", 3), *takes("wood", 4))),)), answer("no"))))
    save, yes = visits(book, 0), GiveAnswer(ASK, AnswerId("yes"))
    assert give(replace(save, economy=holding(save.economy.time, wood=6)), book, yes, Seam()) == Refusal(
        Why.SHORT, short=((StoreId("wood"), units(1)),))
    got = give(replace(save, economy=holding(save.economy.time, wood=7)), book, yes, Seam())
    assert isinstance(got, Given) and amount_in(got.save.economy, StoreId("wood")) == 0


def test_every_cost_of_a_real_answer_is_priced_as_it_is_taken(made: Catalogue) -> None:
    costs = {(q.id, a.id, n): case.value for q in made.questions.values()
             for a in (*q.answers, *q.changes) for n, case in enumerate(a.cost) if case.value}
    stores = sorted({t.store for cost in costs.values() for e in cost for t in e.reaches if isinstance(t, StoreTarget)})
    full, found = holding(**{s: 10_000 for s in stores}), Counter[str]()
    facts = facts_of(made, {(Fact.OPENED, "i-1"): True})   # the camp's fire burns: a night of wood is what the fires take (760)
    town = Loop(full, made, facts).now().town
    for name, cost in costs.items():
        shown, after = changes.price(town, cost), full
        for each in cost:
            after = changes.pay(replace(town, economy=after), each)[0]
        assert shown == {s: n for s in stores if (n := amount_in(full, s) - amount_in(after, s))}, name
        found["priced" if shown else "hours alone"] += 1
        assert bool(shown) or not any(e.on is On.STORE and e.amount for e in cost), f"{name} costs something the page can't price"
    assert found["priced"] > 90, found
