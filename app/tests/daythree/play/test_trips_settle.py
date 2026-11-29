"""A retune of the trips settles: the chapter move that carries retune_trips' edit (tests/daythree/play/moves.py, carried)
saves the shares retune_trips set, and the next look at the same screen turns none of them again
(tests/dayone/player/sinks.py, ride_along). The save is typical's twentytwo at V92's sixth step, written under the
rules whose digest begins 403344d4 (fixtures/saves/twentytwo_typical_v92_403344d4.txt.xz): two of its trips drink one
store the running ledger shows falling, so a read of each against the view before the edit cuts both for the same
fall, and the next retune raises them again."""
import lzma
from functools import cache
from pathlib import Path

import pytest

from ashfall_app.engine import CardShare, Rules, Save, SaveMix, Verb, decide, rebase_logged
from ashfall_app.engine.read.view import view
from tests.daythree.play import moves
from tests.dayone.player import sinks
from tests.shipped_ruleset import ShippedRuleset
from tests.weektwo.weekfour import day_twenty_two

SAVE = Path(__file__).parents[2] / "rules" / "fixtures" / "saves" / "twentytwo_typical_v92_403344d4.txt.xz"
LATER = day_twenty_two("typical")
TRIPS = LATER.sinks.trips


@cache
def text() -> str:
    return lzma.decompress(SAVE.read_bytes()).decode()


def trip_shares(save: Save) -> dict[str, int]:
    mix = next(m for m in save.mixes if m.id == save.active)
    return {str(c.card): c.share_bp for c in mix.components if isinstance(c, CardShare) and c.card in {t.card for t in TRIPS}}


def applied(save: Save, rules: Rules, verbs: tuple[Verb, ...]) -> Save:
    for verb in verbs:
        save = decide(save, rules, save.time, verb)
    return save


def turned(a: dict[str, int], b: dict[str, int]) -> dict[str, tuple[int, int]]:
    return {k: (a[k], b[k]) for k in a if k in b and abs(a[k] - b[k]) >= sinks.RETUNE_BP}


@pytest.fixture(name="at")
def _at(shipped_ruleset: ShippedRuleset) -> tuple[Save, Rules]:
    rules = shipped_ruleset.rs.rules
    return rebase_logged(text(), rules).save, rules


def test_the_saved_screen_is_one_where_the_two_reads_part(at: tuple[Save, Rules]):
    """The case still holds on today's rules: retune_trips turns the trips, and a ride_along read of its edit against the
    same view would turn one of them again by RETUNE_BP or more. If this fails, the fixture no longer shows the case:
    capture a save where it does."""
    save, rules = at
    v = view(save, rules)
    m = sinks.retune_trips(v, rules, save, list(TRIPS), {})
    assert m is not None
    ridden = sinks.ride_along(v, rules, save, tuple(m[1]), TRIPS)
    assert turned(trip_shares(applied(save, rules, m[1])), trip_shares(applied(save, rules, ridden)))


@pytest.mark.xfail(strict=True, reason="ride_along re-reads the trips retune_trips just tuned, against the view before the edit")
def test_a_retune_of_the_trips_settles_within_two_moves(at: tuple[Save, Rules]):
    save, rules = at
    v = view(save, rules)
    tuned = sinks.retune_trips(v, rules, save, list(TRIPS), {})
    assert tuned is not None
    seen = [trip_shares(save)]
    for _ in range(2):
        m = moves.move(view(save, rules), save, rules, LATER, sinks.SINKS["typical"], True, frozenset(), {})
        if m is None or not any(isinstance(x, SaveMix) for x in m[1]):
            break
        save = applied(save, rules, m[1])
        seen.append(trip_shares(save))
    assert len(seen) < 3 or not turned(seen[1], seen[2]), seen
    assert seen[1] == trip_shares(applied(at[0], rules, tuned[1])), "the first move saves retune_trips' shares"
