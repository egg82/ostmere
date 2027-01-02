"""Where Next stands among the rules, in a save that the image before this one can open too (SC75)."""
import json
from dataclasses import replace

from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import AmountMark, Day, MixRule, OnStore, Otherwise
from ashfall_app.engine.core.ids import MixId, StoreId
from ashfall_app.game.save import decode, encode
from tests.game.late_save import small_save

WHEN = [OnStore(StoreId(store), False, AmountMark(1), AmountMark(2)) for store in ("wood", "stones", "roots")]
RULES = (*(MixRule(when, MixId("mine")) for when in WHEN), MixRule(Otherwise(), MixId("mine")))


def test_the_row_is_kept_in_a_tally_and_without_one_it_is_under_every_rule() -> None:
    save = small_save()
    moved = replace(save, economy=replace(save.economy, days={PLAYER: Day(None, RULES, under=(1, 2))}))
    doc = json.loads(encode(moved))
    assert decode(encode(moved)) == moved and "under" not in doc["economy"]["days"][PLAYER]
    assert doc["economy"]["tallies"].pop("under_next") == 2
    assert decode(json.dumps(doc)).economy.days[PLAYER] == Day(None, RULES)
