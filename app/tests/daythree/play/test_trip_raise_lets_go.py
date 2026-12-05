"""A trip a hands rule's fight turned down, then raised back, is turned down again once that rule has come on since the
raise (tests/dayone/player/sinks.py, retune_trip): the rule's tap lands within seconds and holds the hands, so a look
with the hands free never sees it on, only its tap's count grown. The save is the whenever makers play's look at day
7.996, written under the rules whose digest begins c88d8167 (fixtures/saves/makers_whenever_d8_c88d8167.txt.xz):
field_track runs roots down under the roots rule, raised when the rule's forage had been done 720 times, 728 now."""
import lzma
from functools import cache
from pathlib import Path

import pytest

from ashfall_app.engine import Rules, Save, rebase_logged
from ashfall_app.engine.read.view import view
from tests.dayone.player import sinks
from tests.shipped_ruleset import ShippedRuleset
from tests.weekone.content import TRACK_STONES

SAVE = Path(__file__).parents[2] / "rules" / "fixtures" / "saves" / "makers_whenever_d8_c88d8167.txt.xz"
AT_RAISE = 720


@cache
def text() -> str:
    return lzma.decompress(SAVE.read_bytes()).decode()


@pytest.fixture(name="at")
def _at(shipped_ruleset: ShippedRuleset) -> tuple[Save, Rules]:
    rules = shipped_ruleset.rs.rules
    return rebase_logged(text(), rules).save, rules


def test_the_saved_look_fights_the_rule_with_its_tap_done_since(at: tuple[Save, Rules]):
    """The case still holds on today's rules. If this fails, capture a save where it does."""
    save, rules = at
    v = view(save, rules)
    assert sinks.lane_free(v, "hands") and not sinks.rule_on(rules, save, TRACK_STONES)
    assert sinks.fights_a_rule(v, rules, save, TRACK_STONES)
    assert sinks.rule_taps(v, rules, save, TRACK_STONES) > AT_RAISE


def test_a_raised_trip_is_turned_down_once_the_rule_has_tapped_since(at: tuple[Save, Rules]):
    save, rules = at
    marks: sinks.Marks = {TRACK_STONES.card: (sinks.RAISED, AT_RAISE)}
    assert sinks.retune_trip(view(save, rules), rules, save, TRACK_STONES, marks) is not None
    assert marks[TRACK_STONES.card][0] == sinks.RULE_LOW


def test_a_raised_trip_holds_while_the_rule_has_not_tapped_since(at: tuple[Save, Rules]):
    save, rules = at
    v = view(save, rules)
    marks: sinks.Marks = {TRACK_STONES.card: (sinks.RAISED, sinks.rule_taps(v, rules, save, TRACK_STONES))}
    assert sinks.retune_trip(v, rules, save, TRACK_STONES, marks) is None
