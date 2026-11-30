"""Day forty-three's checks on its played routes (docs/design/weeks/week-seven-plan.md, items 1, 3 and 12; verdicts.py):
each push route plays from X15's visit to B30's, week seven's first chapter; W1, SL47, W2, W3, the six stages of the way
and A49 land before B30; every chip shown has a cure; the babysitter ends level with the whenever player; and typical's save at day thirty-nine's end,
written under the rules without day forty-three, loads under today's and plays on with nobody deciding: the turn drains
the last season's four leftovers inside the hour, neither of its chips shows after, the rules written on them stay and
fire nothing, and the arrivals' count runs past its old cap. The bands and the rhythm are the readouts' and the shared
band checks'. The edge check is day forty-four's. Ids only (CLAUDE.md, "Never spoil the owner")."""
from dataclasses import replace
import pytest

from ashfall_app.engine import (
    CardId, ChipId, Order, Save, Segment, StoreId, TapCard, advance, encode, rebase, units, value,
)
from ashfall_app.engine.loop.work import completions
from ashfall_app.engine.unlocks.gates import shown_chips, store_cap
from tests.daythree.play.content import rules3
from tests.daytwo.conftest import PLAY_TIMEOUT_S
from tests.daytwo.play.player import DayTwoPlayer
from tests.dayone.pacing.parity import Measured, compare
from tests.weektwo import weekseven as w7
from tests.weektwo.rebased import Rebased, fired, rules39
from tests.weektwo.routes import FORTY_THREE_PUSH_ROUTES

pytestmark = [pytest.mark.playthrough, pytest.mark.timeout(PLAY_TIMEOUT_S)]
Route = tuple[str, DayTwoPlayer]
TURN_S, HOUR_S = 3628800, 3600
"""t_w1's instant (1008 h), and the hour each drain takes."""
LEFTOVERS = {StoreId("rime"): 24, StoreId("frost_left"): 168, StoreId("post_rime"): 24, StoreId("post_frost_left"): 150}
"""The Clear's four leftovers and their caps: the most a route can carry into the turn."""
DRAINED_CHIPS = (ChipId("frosted"), ChipId("rimed_post"))
DRAINED_CURES = frozenset({CardId("cover_beds"), CardId("n3_cover_beds"), CardId("bank_post"), CardId("n2_bank_post")})
"""The cards the routes' rules on the two drained chips tap (tests/weektwo/weeksix.py, FROST and POST)."""
ARRIVALS, OLD_CAP = StoreId("arrivals"), 40


def drained_by(s: Save) -> int:
    """An hour past the turn, or past the save when it was written after the turn: a save past 1008 h gets W1 at load."""
    return max(s.time, TURN_S) + HOUR_S


def drained_rules(s: Save) -> list[Order]:
    return [o for o in s.orders if isinstance(o.then, TapCard) and o.then.card in DRAINED_CURES]


def banked(r: Rebased) -> Save:
    """The save at day thirty-nine's end with the four leftovers at their caps, as on a route that left the Clear's chores
    undone, loaded under today's rules. Banked before the load: a save past the turn meets W1 at load, and banked after,
    the leftovers would refill behind triggers that already saw them spent."""
    s = r.before
    full = replace(s, stores=tuple(replace(x, segment=Segment(s.time, units(LEFTOVERS[x.store]), 0))
                                   if x.store in LEFTOVERS else x for x in s.stores))
    return rebase(encode(full, rules39()), rules3())


def test_a_save_from_day_thirty_nines_end_loads_under_day_forty_three_and_plays_on(rebased_thirtynine: Rebased):
    r = rebased_thirtynine
    assert fired(r.before, rules39(), "t_x15"), "the replay under day thirty-nine's rules reached X15"
    assert all(fired(r.later, rules3(), t) for t in ("t_w1", "t_fish_again", "t_w2")), "the turn and its clock"
    assert not fired(r.later, rules3(), "t_b30"), "t_b30 waits on the way and A49, which nobody tapped"


def test_the_turn_drains_the_four_leftovers_inside_the_hour_and_neither_chip_shows_after(rebased_thirtynine: Rebased):
    r, rules = rebased_thirtynine, rules3()
    full = banked(r)
    assert all(value(full, rules, store, full.time) == units(cap) for store, cap in LEFTOVERS.items())
    for at in (advance(full, rules, drained_by(full)), advance(full, rules, r.later.time)):
        for store in LEFTOVERS:
            assert value(at, rules, store, at.time) == 0, (store, at.time)
        for chip in DRAINED_CHIPS:
            assert chip not in shown_chips(at, rules), (chip, at.time)


def test_the_rules_on_the_drained_chips_stay_and_fire_nothing(rebased_thirtynine: Rebased):
    r, rules = rebased_thirtynine, rules3()
    full = banked(r)
    kept = drained_rules(full)
    assert kept, "typical wrote a rule on a drained chip in week six (the control)"
    drained = advance(full, rules, drained_by(full))
    later = advance(full, rules, r.later.time)
    assert drained_rules(later) == kept
    assert [completions(later, rules, c) for c in sorted(DRAINED_CURES)] == \
        [completions(drained, rules, c) for c in sorted(DRAINED_CURES)]


def test_the_arrivals_count_runs_past_its_old_cap_after_the_turn(rebased_thirtynine: Rebased):
    r, rules = rebased_thirtynine, rules3()
    assert store_cap(r.before, rules39(), ARRIVALS) == units(OLD_CAP), "the control: the cap before the turn"
    assert store_cap(r.later, rules, ARRIVALS) == units(OLD_CAP * 3 // 2)


@pytest.mark.parametrize("fortythree_route", FORTY_THREE_PUSH_ROUTES, indirect=True)
def test_the_route_plays_day_forty_three_to_b30(fortythree_route: Route):
    name, p = fortythree_route
    assert p.stop_beat() == "B30" and "B30" in p.seen_at, f"{name} saw B30"
    assert {"W1", "SL47", "W2", "W3", "A49"} <= set(p.landed_at), name
    assert completions(p.save, p.rules, w7.LAMP_WAY) == 6 and completions(p.save, p.rules, w7.GO_IN_ALONE) == 1, name


def test_every_chip_shown_in_day_forty_three_has_a_cure(fortythree_cures: list[str]):
    assert fortythree_cures == []


def test_the_babysitter_ends_level_across_day_forty_three(two_am_fortythree_run: tuple[Measured, Measured]):
    assert compare(*two_am_fortythree_run) == []
