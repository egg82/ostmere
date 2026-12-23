"""The player sets the opening's queue, and it goes on with the page closed (ruling 463)."""
import pytest

from ashfall_app.economy.state import Queued, QueuedMix, QueuedTap
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.game.actions import Refusal, SetQueue, Why
from ashfall_app.game.api import Done, act, advance
from ashfall_app.game.save import decode, encode
from tests.economy.small import HOUR
from tests.game.opening.test_refused_taps import LONG, RACK, made, there


def test_a_queued_card_that_is_short_starts_once_the_store_is_there_with_the_page_closed() -> None:
    catalogue = made(True)
    save = there(catalogue, ore=60)
    got = act(save, catalogue, HOUR, SetQueue((QueuedTap(RACK, 1), QueuedTap(RACK, 2))), save.actions)
    assert isinstance(got, Done) and decode(encode(got.save)) == got.save
    later = advance(got.save, catalogue, LONG).save
    assert later.economy.cards[RACK].stage >= 1 and len(later.economy.orders.queue) < 2


@pytest.mark.parametrize(("queue", "why"), [
    ((QueuedTap(CardId("nothing"), 1),), Why.GONE), ((QueuedMix(MixId("nothing"), StoreId("ore"), 1),), Why.GONE),
    (tuple(QueuedTap(RACK, n) for n in range(1, 66)), Why.BAD_SHAPE)])
def test_what_the_queue_does_not_take_is_refused(queue: tuple[Queued, ...], why: Why) -> None:
    catalogue = made(True)
    save = there(catalogue, ore=60)
    assert act(save, catalogue, HOUR, SetQueue(queue), save.actions) == Refusal(why)


def test_a_card_that_is_not_the_openings_is_refused_and_64_entries_are_not() -> None:
    late, early = made(False), made(True)
    full = SetQueue(tuple(QueuedTap(RACK, n) for n in range(1, 65)))
    assert act(there(late, ore=60), late, HOUR, full, there(late, ore=60).actions) == Refusal(Why.GONE)
    assert isinstance(act(there(early, ore=60), early, HOUR, full, there(early, ore=60).actions), Done)
