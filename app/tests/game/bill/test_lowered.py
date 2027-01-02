"""A line that lowers a setting, over a whole save: it is paid as far down as the stores go, and raising the setting again is paid for at once."""
from dataclasses import replace

import pytest

from ashfall_app.design.cards import Setting
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Op
from ashfall_app.design.effects import Effect, On, Per
from ashfall_app.design.ids import EffectId, StateId
from ashfall_app.design.records import StateKind
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import ChangeSetting, Why
from ashfall_app.game.save import Save
from tests.economy.small import rate
from tests.game.bill.test_bill import begun, has, known, made, owed, stands, turned
from tests.game.bill.test_bill_by_hand import after, refused, with_hair
from tests.game.joined import job
from tests.story import small as story
from tests.story.small import sets

KEPT = StateId("kept")
VALUES = ("both", "one", "none")


def at(value: str, name: str, n: int, on: On) -> Effect:
    return rate(name, on, "hair", -n, Per.SEASON, when=Atom(Fact.STATE, "kept", Op.IS, value))


@pytest.fixture(scope="module")
def book() -> Catalogue:
    """Six hairs keep one and twelve both. Laying one again is ten."""
    line = replace(owed("keep"), lowers=KEPT, unpaid_sets=sets(short=True), price=(EffectId("keep_both"), EffectId("keep_one")), back=(EffectId("again_one"), EffectId("again_both")))
    rates = (at("both", "keep_both", 12, On.STORE), at("one", "keep_one", 6, On.STORE), at("one", "again_one", 10, On.SHOWN), at("none", "again_both", 20, On.SHOWN))
    out = made((line,), rates, cards=(job("works", 1, settings=(Setting(KEPT, (Case(ALWAYS, VALUES),)),)),), states=("short",))
    return known(replace(out, states={**out.states, KEPT: replace(story.state("kept", StateKind.CHOICE), values=VALUES)}))


def drift(book: Catalogue, hair: int) -> Save:
    return turned(begun(book, states={"kept": "both"}, hair=hair), book)


@pytest.mark.parametrize(("hair", "kept", "left"), [(12, "both", 0), (11, "one", 5), (6, "one", 0), (5, "none", 5)])
def test_as_much_is_kept_as_the_stores_can_pay_for(book: Catalogue, hair: int, kept: str, left: int) -> None:
    save = drift(book, hair)
    assert (stands(save, "kept"), has(save), stands(save, "short")) == (kept, left, None if kept == "both" else True)


def test_raising_it_is_paid_for_at_once_or_refused_and_lowering_it_gives_nothing(book: Catalogue) -> None:
    def to(value: str) -> ChangeSetting:
        return ChangeSetting(CardId("works"), KEPT, value)
    none = drift(book, 0)
    got = refused(with_hair(none, 19), book, to("both"))
    assert (got.why, got.short) == (Why.SHORT, ((StoreId("hair"), units(1)),))
    one = after(with_hair(none, 19), book, to("one"))
    assert (stands(one, "kept"), has(one), stands(one, "short")) == ("one", 9, None)
    assert has(after(one, book, to("none"))) == 9
