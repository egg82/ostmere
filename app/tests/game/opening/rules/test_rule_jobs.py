"""What a rule can be set to tap (SC75): the player's own jobs. A crew's job goes by the same name as the player's and isn't theirs."""
from collections import Counter

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.game.api import view
from tests.game.opening.cut_in.test_ready_starts import KEPT, kept
from tests.game.opening.player import catalogue


@pytest.mark.parametrize("at", KEPT)
def test_no_name_stands_twice(at: int) -> None:
    offered = [card for card in wire_view(view(kept(at), catalogue()[0])).cards if card.queue_as is not None]
    assert offered and [name for name, n in Counter(card.name for card in offered).items() if n > 1] == []
