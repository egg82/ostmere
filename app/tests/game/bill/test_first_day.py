"""Rulings 432 and 435: a season whose bill waits (`bill_from`), and what is set aside for an open build before a line (`after`)."""
from dataclasses import replace

import pytest

from ashfall_app.design.cards import BillLine, Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Atom, Fact, Op
from ashfall_app.design.ids import BeatId
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import advance, visit
from ashfall_app.game.save import Save
from tests.economy.small import DAY
from tests.game.bill.test_bill import begun, by_days, fee, has, known, late, made, owed, stands, turned
from tests.game.joined import FIRST, job
from tests.story import small as story
from tests.story.small import flag, sets

LIFTED = Atom(Fact.SEEN, "lift_night", Op.TRUE)


def waiting(*lines: BillLine, hair: int = 2) -> Catalogue:
    """The Still's bill waits for the lift, as `still_turn` has it."""
    out = made(lines, tuple(fee(str(line.id), hair) for line in lines), states=("ward",))
    still = BeatId("to_still")
    return known(replace(out, beats={**out.beats, still: replace(out.beats[still], bill_from=LIFTED)}))


def lifted(save: Save, book_: Catalogue, day: int) -> Save:
    """A visit on that day of the season that plays the lift, which itself pays nothing. The one before it is for whoever was long away."""
    back = visit(save, book_, FIRST + (day - 2) * DAY + 60, True).save
    out = visit(story.with_states(back, lift=True), book_, back.economy.time + 60, True).save
    assert BeatId("lift_night") in out.story.seen and has(out) == has(save)
    return out


def test_the_bill_waits_for_the_first_visit_after_what_it_waits_for():
    book_ = waiting(owed("a"))
    still = turned(begun(book_, hair=30), book_, "still")
    assert has(still) == 30 and by_days(still, book_, 20, True) == []
    lift = lifted(still, book_, 5)
    assert has(lift) == 30 and has(advance(lift, book_, FIRST + 20 * DAY).save) == 30
    after = visit(lift, book_, FIRST + 5 * DAY + 60, True).save
    assert has(after) == 28 and has(visit(after, book_, FIRST + 5 * DAY + 120, True).save) == 28


def test_that_visit_is_day_one_and_the_tenth_day_and_the_weeks_go_by_it():
    book_ = waiting(owed("a"))
    lift = lifted(turned(begun(book_, hair=30), book_, "still"), book_, 5)
    after = visit(lift, book_, FIRST + 5 * DAY + 60, True).save
    paid = list[int]()
    for dawn in range(6, 26):
        before = has(after)
        after = advance(after, book_, FIRST + dawn * DAY).save
        paid += [dawn - 5 + 1] if has(after) != before else []
        after = visit(after, book_, FIRST + dawn * DAY + 60, True).save
    assert paid == [10, 17]


def test_the_next_season_goes_by_its_own_turn_and_the_next_still_waits_for_what_already_holds():
    book_ = waiting(owed("a"))
    lift = lifted(turned(begun(book_, hair=60), book_, "still"), book_, 3)
    after = visit(lift, book_, FIRST + 2 * DAY + 60, True).save
    clear = turned(after, book_, "clear", FIRST + 2 * DAY + 90)
    assert has(clear) == 56
    paid = list[int]()
    for dawn in range(3, 15):
        before = has(clear)
        clear = advance(clear, book_, FIRST + dawn * DAY).save
        paid += [dawn - 2 + 1] if has(clear) != before else []
        clear = visit(clear, book_, FIRST + dawn * DAY + 60, True).save
    assert paid == [10]


def test_a_season_that_ends_before_its_bill_began_owes_nothing_and_the_next_is_paid_at_the_turn():
    book_ = waiting(owed("a"))
    still = turned(begun(book_, hair=30), book_, "still")
    assert has(turned(still, book_, "drift", 200)) == 28


def test_what_already_holds_as_the_season_turns_is_no_wait():
    book_ = waiting(owed("a"))
    save = visit(story.with_states(begun(book_, hair=30), lift=True), book_, 50, True).save
    assert has(turned(save, book_, "still")) == 28


def test_until_the_bill_begins_nothing_is_called_unpaid():
    book_ = waiting(owed("ward", sets=sets(ward=True), unpaid_sets=sets(ward=None)))
    still = turned(begun(book_, states={"ward": True}, hair=0), book_, "still")
    assert not late(still) and stands(still, "ward") is True


def stakes(opens: str) -> Card:
    return replace(job("stakes", 1, needs={"hair": 5}), when=Atom(Fact.STATE, "season", Op.IS, opens))


@pytest.mark.parametrize(("hair", "after", "unpaid"), [(10, True, {"a"}), (11, True, set[str]()), (10, False, set[str]())])
def test_a_build_that_opens_with_the_season_has_first_call_on_what_it_still_wants(hair: int, after: bool, unpaid: set[str]):
    """The turn itself opens it, so nothing has been carried to its pile as the bill is taken."""
    line = owed("a", after=(CardId("stakes"),) if after else ())
    book_ = known(made((line,), (fee("a", 6),), cards=(stakes("drift"),)))
    assert late(turned(begun(book_, hair=hair), book_)) == unpaid


def test_a_build_that_isnt_open_or_that_the_line_doesnt_name_has_no_call():
    shut = known(made((owed("a", after=(CardId("stakes"),)),), (fee("a", 6),), cards=(stakes("clear"),)))
    assert not late(turned(begun(shut, "still", hair=6), shut))
    other = known(made((owed("a", after=(CardId("bed"),)),), (fee("a", 6),), cards=(stakes("drift"), job("bed", 1, when=flag("never")))))
    assert not late(turned(begun(other, hair=6), other))
