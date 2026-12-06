"""A trip that runs down a store one of the player's hands rules keeps (fights_a_rule) is never turned up for it
(tests/dayone/player/sinks.py, retune_trip): the page's preview sets the rule's taps aside, so it can show a share above
the trip's that the running ledger shows drinking the store. The save is the typical play's look at day 15.050 in
chapter fifteen, written under the rules whose digest begins c88d8167 (fixtures/saves/fifteen_typical_d15_c88d8167.txt.xz):
field_track sits at 1391 drawing damp_wood down, the preview holding 1600."""
import lzma
from functools import cache
from pathlib import Path

import pytest

from ashfall_app.engine import CardShare, Rules, Save, rebase_logged
from ashfall_app.engine.read.view import view
from tests.dayone.player import sinks
from tests.shipped_ruleset import ShippedRuleset
from tests.weekone.content import TRACK_STONES

SAVE = Path(__file__).parents[2] / "rules" / "fixtures" / "saves" / "fifteen_typical_d15_c88d8167.txt.xz"


@cache
def text() -> str:
    return lzma.decompress(SAVE.read_bytes()).decode()


@pytest.fixture(name="at")
def _at(shipped_ruleset: ShippedRuleset) -> tuple[Save, Rules]:
    rules = shipped_ruleset.rs.rules
    return rebase_logged(text(), rules).save, rules


def share(save: Save) -> int:
    return next(c.share_bp for m in save.mixes if m.id == save.active for c in m.components
                if isinstance(c, CardShare) and c.card == TRACK_STONES.card)


def test_the_saved_look_fights_a_rule_with_the_preview_above_the_share(at: tuple[Save, Rules]):
    """The case still holds on today's rules. If this fails, capture a save where it does."""
    save, rules = at
    v = view(save, rules)
    assert sinks.lane_free(v, "hands") and sinks.fights_a_rule(v, rules, save, TRACK_STONES)
    assert sinks.tuned_share(rules, save, TRACK_STONES) >= share(save) + sinks.TUNE_STEP_BP


def test_a_trip_fighting_a_rule_is_not_turned_up(at: tuple[Save, Rules]):
    save, rules = at
    marks: sinks.Marks = {}
    assert sinks.retune_trip(view(save, rules), rules, save, TRACK_STONES, marks) is None
    assert TRACK_STONES.card not in marks
