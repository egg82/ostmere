"""EN38 holds for a card that sends its own people: they can be taken off."""
import pytest

from ashfall_app.game.api import advance
from tests.economy.cardlife.test_parties import A, walk
from tests.economy.small import HOUR
from tests.game.joined import start
from tests.game.test_send import NEVER, made, out, tap


@pytest.mark.xfail(strict=True, reason="WR2-1")
def test_a_card_that_sends_its_own_offers_a_stop() -> None:
    game = made(walk(stages=None, waits=NEVER, empty=(A,)))
    save = advance(start(game), game, HOUR).save
    assert out(save) == (A,) and tap(save, game) is not None
