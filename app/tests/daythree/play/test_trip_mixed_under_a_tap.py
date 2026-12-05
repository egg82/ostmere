"""A trip first mixed while a tap holds the hands goes in at the share the page's preview shows holding, not its own
(tests/dayone/player/sinks.py, mix_trip): the mix editor reads its rates with the hands' tap set aside
(contract/goals/store-rows.txt), so the player has the rates to tune by. The save is the whenever makers play's look at
day 2.0466, written under the rules whose digest begins c88d8167 (fixtures/saves/makers_whenever_d2_c88d8167.txt.xz):
track_end holds the hands as field_track's damp-wood line is first drawn."""
import lzma
from functools import cache
from pathlib import Path

import pytest

from ashfall_app.engine import CardShare, Rules, Save, SaveMix, rebase_logged
from ashfall_app.engine.read.view import view
from tests.daythree.play.content import TRACK_DAMP
from tests.dayone.player import sinks
from tests.shipped_ruleset import ShippedRuleset

SAVE = Path(__file__).parents[2] / "rules" / "fixtures" / "saves" / "makers_whenever_d2_c88d8167.txt.xz"
KEPT = frozenset({str(TRACK_DAMP.supply)})


@cache
def text() -> str:
    return lzma.decompress(SAVE.read_bytes()).decode()


@pytest.fixture(name="at")
def _at(shipped_ruleset: ShippedRuleset) -> tuple[Save, Rules]:
    rules = shipped_ruleset.rs.rules
    return rebase_logged(text(), rules).save, rules


def test_the_saved_look_mixes_the_trip_under_a_tap_below_its_own_share(at: tuple[Save, Rules]):
    """The case still holds on today's rules. If this fails, capture a save where it does."""
    save, rules = at
    assert not sinks.lane_free(view(save, rules), "hands") and not sinks.in_mix(save, TRACK_DAMP)
    assert sinks.tuned_share(rules, save, TRACK_DAMP) <= TRACK_DAMP.share_bp - sinks.TUNE_STEP_BP


def test_a_trip_mixed_under_a_tap_takes_the_previewed_share(at: tuple[Save, Rules]):
    save, rules = at
    m = sinks.mix_trip(view(save, rules), rules, save, TRACK_DAMP, KEPT)
    assert m is not None
    mix = next(x.mix for x in m[1] if isinstance(x, SaveMix))
    share = next(c.share_bp for c in mix.components if isinstance(c, CardShare) and c.card == TRACK_DAMP.card)
    assert share == sinks.tuned_share(rules, save, TRACK_DAMP)
