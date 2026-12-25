"""How often a card that repeats was done, whoever asked for it: a tap, the queue, a rule or a share of the mix (#1063)."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import Again, Card
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.ids import OPENING, PLAYER
from ashfall_app.economy.cards import send
from ashfall_app.economy.hands import line_runs
from ashfall_app.economy.hands.times import round_now, times_done
from ashfall_app.economy.orders import QueueSet, ordered
from ashfall_app.economy.state import Day, Queued, QueuedRun
from ashfall_app.engine.core.ids import CardId
from tests.economy.hands.test_hands import CUT, DIG, mix, town
from tests.economy.hands.queue.test_hands_queue import REST
from tests.economy.small import HOUR, OPEN, Played, small, through

DUG, RESTED = CardId("dig"), CardId("rest")
ONE = QueuedRun(DUG)


def line(card: Card, hours: Fraction) -> Card:
    return replace(card, stretch=OPENING, again=Again.TAP, work_hh=(Case(ALWAYS, hours),))


MADE = small(cards=(line(DIG, Fraction(2)), line(CUT, Fraction(1)), REST))


def begun(*queue: Queued, dig: int = 0, rest: int = 0) -> Played:
    loop = town(MADE, mix("both", cut=10_000 - dig - rest, dig=dig, rest=rest), days={PLAYER: Day(mix("both").id)}, facts=OPEN)
    loop.economy = ordered(loop.now().town, QueueSet(queue))
    return through(loop, 0)


def times(loop: Played, card: CardId = DUG) -> int | None:
    return times_done(loop.economy, MADE.cards[card], loop.now().town.facts)


def test_a_run_of_the_queue_is_one_once_its_work_is_done() -> None:
    loop = through(begun(ONE, ONE), 2 * HOUR - 1)
    assert times(loop) == 0
    assert times(through(loop, 2 * HOUR)) == 1 and times(through(loop, 9 * HOUR)) == 2


def test_a_share_of_the_mix_counts_by_the_work_it_puts_in() -> None:
    loop = through(begun(dig=5_000), 4 * HOUR - 1)
    assert times(loop) == 0 and times(through(loop, 4 * HOUR)) == 1 and times(through(loop, 13 * HOUR)) == 3


def round_of(loop: Played) -> tuple[int, int] | None:
    at = loop.now()
    return round_now(at.town, at.table.each, MADE.cards[DUG])


def test_a_share_is_part_way_through_a_round_that_ends_at_its_pace() -> None:
    """Half the hands do a two-hour round in four, and then begin another."""
    loop = through(begun(dig=5_000), HOUR)
    assert round_of(loop) == (HOUR // 2, 4 * HOUR)
    assert round_of(through(loop, 5 * HOUR)) == (HOUR // 2, 8 * HOUR)


def test_a_line_with_no_share_and_one_that_waits_for_a_run_have_no_round() -> None:
    assert round_of(begun()) is None
    waits = through(begun(QueuedRun(CardId("cut")), dig=5_000), HOUR // 2)
    assert round_of(waits) is None
    assert round_of(through(waits, HOUR)) == (0, 5 * HOUR), "the mix has the hands again"


def test_a_run_and_a_share_count_together() -> None:
    """Two hours of the run are one, and four of half the hands another."""
    assert times(through(begun(ONE, dig=5_000), 6 * HOUR)) == 2


def test_a_run_that_ends_between_two_seconds_is_one_and_no_more(monkeypatch: pytest.MonkeyPatch) -> None:
    """A level makes a round of ten seconds take 7.5, so the hands are on it for 8."""
    def quick(*_: object) -> Fraction:
        return Fraction(4, 3)
    monkeypatch.setattr(line_runs, "faster", quick)
    made = small(cards=(line(DIG, Fraction(10, HOUR)), CUT))
    loop = town(made, mix("cut", cut=10_000), days={PLAYER: Day(mix("cut").id)}, facts=OPEN)
    loop.economy = ordered(loop.now().town, QueueSet((ONE,) * 20))
    through(loop, HOUR)
    assert loop.economy.orders.queue == () and times_done(loop.economy, made.cards[DUG], loop.now().town.facts) == 20


@pytest.mark.parametrize("cuts", [(1, 777, 5000), (3600, 3601), ()])
def test_looking_in_between_changes_nothing(cuts: tuple[int, ...]) -> None:
    whole, cut = through(begun(ONE, dig=3_333), 9 * HOUR), begun(ONE, dig=3_333)
    for at in cuts:
        through(cut, at)
    assert through(cut, 9 * HOUR).economy == whole.economy


def test_a_card_with_a_bar_of_its_own_counts_by_tap_and_by_share() -> None:
    loop = through(begun(rest=5_000), 4 * HOUR)
    assert times(loop, RESTED) == 1
    loop.economy = send(loop.economy, RESTED, ())
    assert times(through(loop, 6 * HOUR), RESTED) == 2
