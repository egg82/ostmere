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


@pytest.fixture(name="at", scope="module")
def _at(shipped_ruleset: ShippedRuleset) -> tuple[Save, Rules]:
    rules = shipped_ruleset.rs.rules
    return rebase_logged(text(), rules).save, rules


@pytest.fixture(name="tuned", scope="module")
def _tuned(at: tuple[Save, Rules]) -> tuple[Verb, ...]:
    """The verbs of retune_trips' edit on the saved screen, worked out once for both tests: it is the dearest step of each."""
    save, rules = at
    m = sinks.retune_trips(view(save, rules), rules, save, list(TRIPS), {})
    assert m is not None
    return tuple(m[1])


def test_the_saved_screen_is_one_where_the_two_reads_part(at: tuple[Save, Rules], tuned: tuple[Verb, ...]):
    """The case still holds on today's rules: retune_trips turns the trips, and a ride_along read of its edit against the
    same view would turn one of them again by RETUNE_BP or more. If this fails, the fixture no longer shows the case:
    capture a save where it does."""
    save, rules = at
    ridden = sinks.ride_along(view(save, rules), rules, save, tuned, TRIPS)
    assert turned(trip_shares(applied(save, rules, tuned)), trip_shares(applied(save, rules, ridden)))


def test_a_retune_of_the_trips_settles_within_two_moves(at: tuple[Save, Rules], tuned: tuple[Verb, ...]):
    save, rules = at
    seen = [trip_shares(save)]
    for _ in range(2):
        m = moves.move(view(save, rules), save, rules, LATER, sinks.SINKS["typical"], True, frozenset(), {})
        if m is None or not any(isinstance(x, SaveMix) for x in m[1]):
            break
        save = applied(save, rules, m[1])
        seen.append(trip_shares(save))
    assert len(seen) < 3 or not turned(seen[1], seen[2]), seen
    assert seen[1] == trip_shares(applied(at[0], rules, tuned)), "the first move saves retune_trips' shares"
