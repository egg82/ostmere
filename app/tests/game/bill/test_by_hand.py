"""EN64: the season's list. A line that stands unpaid can be paid from it on any day, the player puts it in order, and it says what each
line costs and when any of it next falls due."""
from dataclasses import replace

import pytest

from ashfall_app.design.cards import BillLine, Due
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.ids import BeatId, BillId
from ashfall_app.design.records import Screen
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import Action, OrderList, PayBill, Refusal, SetOrder, Why
from ashfall_app.game.api import Done, act, advance, view, visit
from ashfall_app.game.save import Save
from ashfall_app.game.screen import BillView
from ashfall_app.game.work import Named
from tests.economy.small import DAY
from tests.game.bill.test_bill import FEES, THREE, begun, fee, has, hours, known, late, made, owed, stands, turned
from tests.game.bill.test_first_day import waiting
from tests.game.joined import FIRST
from tests.story import small as story
from tests.story.small import flag, sets

LATER = 200
TURN = frozenset({Due.TURN})
PAY = PayBill(BillId("ward"))


def with_hair(save: Save, n: int) -> Save:
    stores = {**save.economy.stores, StoreId("hair"): put(units(n), save.economy.time)}
    return replace(save, economy=replace(save.economy, stores=stores))


def after(save: Save, book_: Catalogue, action: Action, at: int = LATER) -> Save:
    done = act(save, book_, at, action, save.actions)
    assert isinstance(done, Done), done
    return done.save


def refused(save: Save, book_: Catalogue, action: Action) -> Refusal:
    got = act(save, book_, LATER, action, save.actions)
    assert isinstance(got, Refusal)
    return got


def order(*names: str) -> SetOrder:
    return SetOrder(OrderList.BILL, tuple(BillId(name) for name in names))


def read(save: Save) -> Save:
    """Its scenes have been on screen, so that a view shows what they set."""
    return replace(save, story=replace(save.story, unshown=()))


def shown(save: Save, book_: Catalogue) -> BillView:
    bill = view(read(save), book_).bill
    assert bill is not None
    return bill


def rows(save: Save, book_: Catalogue) -> list[str]:
    return [str(row.line) for row in shown(save, book_).rows]


WARD = owed("ward", sets=sets(ward=True), unpaid_sets=sets(ward=None))


def warded(line: BillLine = WARD) -> tuple[Catalogue, Save]:
    """The turn has come with one hair too few, and the ward is down."""
    book_ = known(made((line,), (fee("ward", 6),), states=("ward",)))
    save = turned(begun(book_, states={"ward": True}, hair=5), book_)
    assert late(save) == {"ward"} and stands(save, "ward") is None
    return book_, save


def test_an_unpaid_line_is_paid_from_the_list_on_any_day_and_is_as_if_it_had_been_paid():
    book_, save = warded()
    paid = after(with_hair(save, 7), book_, PAY)
    assert has(paid) == 1 and not late(paid) and stands(paid, "ward") is True
    assert refused(paid, book_, PAY).why is Why.GONE


def test_what_is_paid_by_hand_falls_due_again_at_its_next_time():
    book_, save = warded()
    paid = after(with_hair(save, 20), book_, PAY, FIRST + 3 * DAY)
    assert has(paid) == 14 and has(advance(paid, book_, FIRST + 8 * DAY).save) == 8


def test_a_line_that_the_stores_cant_pay_whole_is_refused_with_what_is_short():
    book_, save = warded()
    got = refused(save, book_, PAY)
    assert (got.why, got.short) == (Why.SHORT, ((StoreId("hair"), units(1)),))


def test_a_line_that_is_asked_again_or_built_again_isnt_paid_from_the_list():
    book_, save = warded(replace(WARD, back=None))
    assert refused(with_hair(save, 20), book_, PAY).why is Why.GONE and not shown(save, book_).rows[0].unpaid


def test_nothing_is_paid_or_put_in_order_after_the_bill_has_ended():
    book_, save = warded()
    over = story.with_states(with_hair(save, 20), o_go_on=True)
    assert [refused(over, book_, action).why for action in (PAY, order("ward"))] == [Why.GONE] * 2 and view(over, book_).bill is None


def test_a_season_whose_bill_waits_has_no_list_yet():
    book_ = waiting(owed("ward"), hair=6)
    save = turned(turned(begun(book_, hair=5), book_), book_, "still", 150)
    assert late(save) == {"ward"} and view(read(save), book_).bill is None
    assert refused(with_hair(save, 20), book_, PAY).why is Why.GONE


def test_the_bill_runs_in_the_order_the_player_puts_it_in():
    book_ = known(made(THREE, FEES))
    save = after(begun(book_, hair=20), book_, order("b", "a", "c"))
    assert rows(save, book_) == ["b", "a", "c"] and view(save, book_).orders.bill == ("b", "a", "c")
    assert late(turned(save, book_, at=300)) == {"a", "c"}


def test_a_line_of_another_season_keeps_its_place_as_this_seasons_are_moved():
    lines = (owed("a", order=1), owed("snow", order=2, seasons=frozenset({"drift"})), owed("c", order=3))
    book_ = known(made(lines, (fee("a", 1), fee("snow", 1), fee("c", 1))))
    save = after(begun(book_, hair=20), book_, order("c", "a"))
    assert rows(save, book_) == ["c", "a"] and rows(turned(save, book_, at=300), book_) == ["c", "snow", "a"]


@pytest.mark.parametrize(("given", "why"), [
    (("a", "b"), Why.GONE), (("a", "b", "c", "d"), Why.GONE), ((), Why.GONE), (("a", "b", "c", "c"), Why.BAD_SHAPE)])
def test_an_order_that_isnt_the_whole_list_is_refused(given: tuple[str, ...], why: Why):
    book_ = known(made((*THREE, owed("d", joins=flag("never"))), (*FEES, fee("d", 1))))
    assert refused(begun(book_, hair=20), book_, order(*given)).why is why


def test_the_list_says_what_each_line_costs_now_and_which_can_be_paid():
    lines = (owed("a", order=1), owed("dig", order=2), owed("snow", order=3, seasons=frozenset({"drift"})), owed("b", order=4))
    book_ = known(made(lines, (fee("a", 2), hours("dig", 30), fee("snow", 9), fee("b", 1))))
    save = turned(begun(book_, hair=4), book_)
    clear = turned(save, book_, "clear", 300)
    assert [(str(r.line), dict(r.price), r.hours, r.unpaid) for r in shown(clear, book_).rows] == [
        ("a", {"hair": units(2)}, 0, True), ("dig", {}, 30 * 3600, False), ("snow", {"hair": units(9)}, 0, True),
        ("b", {"hair": units(1)}, 0, False)]
    assert has(after(with_hair(clear, 9), book_, PayBill(BillId("snow")), 400)) == 0


def test_the_list_says_when_the_bill_next_falls_due_and_it_does():
    book_ = known(made((owed("a"),), (fee("a", 2),)))
    save = turned(begun(book_, hair=30), book_)
    for day in (10, 17, 24):
        due = shown(save, book_).due_at
        assert due is not None and due == FIRST + (day - 2) * DAY
        before = visit(save, book_, due - 60, True).save
        assert has(advance(before, book_, due - 1).save) == has(save) and shown(before, book_).due_at == due
        save = advance(before, book_, due).save
        assert has(save) == has(before) - 2


def test_a_bill_that_waited_falls_due_by_its_own_first_day():
    book_ = waiting(owed("a"))
    still = visit(turned(begun(book_, hair=30), book_, "still"), book_, FIRST + 60, True).save
    lift = visit(story.with_states(still, lift=True), book_, FIRST + DAY + 60, True).save
    assert BeatId("lift_night") in lift.story.seen
    save = visit(lift, book_, FIRST + 2 * DAY + 60, True).save
    assert shown(save, book_).due_at == FIRST + 11 * DAY


@pytest.mark.parametrize(("pays", "due"), [(TURN, None), (TURN | {Due.WEEKLY}, FIRST + 15 * DAY)])
def test_a_dawn_that_takes_nothing_isnt_called_due(pays: frozenset[Due], due: int | None):
    book_ = known(made((owed("a", pays=pays), owed("b", seasons=frozenset({"still"}))), (fee("a", 2), fee("b", 1))))
    assert shown(turned(begun(book_, hair=30), book_), book_).due_at == due


def test_a_view_has_every_name_the_list_needs():
    words = tuple(Screen("ui-words", f"{kind}:{name}", ALWAYS, {"kind": kind, "text": f"the {name}"}) for kind, name in (("bill", "a"), ("item", "hair")))
    book_ = made((owed("a"),), (fee("a", 2),))
    book_ = known(replace(book_, screens=(*book_.screens, *words)))
    names = view(read(turned(begun(book_, hair=30), book_)), book_).names
    assert (names[Named.BILL, "a"], names[Named.STORE, "hair"]) == ("the a", "the hair")
