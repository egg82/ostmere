"""A save from before an answer's hours had an entry of Next (96d) has its claim alone."""
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER, EffectId
from ashfall_app.economy.state import Claim, QueuedHours
from ashfall_app.engine.core.segments import Segment
from ashfall_app.game.api import new_save
from ashfall_app.game.save import decode, encode
from tests.story.conftest import made as whole

__all__ = ["whole"]


def test_hours_that_an_old_save_owes_load_as_one_entry_of_next(whole: Catalogue) -> None:
    save = new_save(whole, 1, 6 * 3600)
    now = save.economy.time
    claim = Claim(EffectId("owed"), PLAYER, Segment(now, 0, 0), 3600, words="a")
    once = decode(encode(replace(save, economy=replace(save.economy, claims=(claim,)))))
    assert once.economy.orders.queue == (QueuedHours(claim.source, now),)
    assert decode(encode(once)).economy.orders.queue == once.economy.orders.queue
