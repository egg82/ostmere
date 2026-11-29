"""Day forty-three's checks on its played routes (docs/design/weeks/week-seven-plan.md, items 1, 3 and 12; verdicts.py):
each push route plays from X15's visit to B30's, week seven's first chapter and the edge of written content; W1, SL47,
W2, W3, the six stages of the way and A49 land before B30; every chip shown has a cure; the babysitter ends level with
the whenever player; past B30 nothing in the content tells another moment; and typical's save at day thirty-nine's end,
written under the rules without day forty-three, loads under today's and plays on with nobody deciding: the turn drains
the last season's four leftovers inside the hour, neither of its chips shows after, the rules written on them stay and
fire nothing, and the arrivals' count runs past its old cap. The bands and the rhythm are the readouts' and the shared
band checks'. Ids only (CLAUDE.md, "Never spoil the owner")."""
from dataclasses import replace
from functools import cache

import pytest

from ashfall_app.engine import CardId, ChipId, Order, Save, Segment, StoreId, TapCard, TriggerId, advance, units, value
from ashfall_app.engine.loop.work import completions
from ashfall_app.engine.unlocks.gates import shown_chips, store_cap
from ashfall_app.rules.schema import load_opening
from tests.daythree.play.content import rules3
from tests.daytwo.conftest import PLAY_TIMEOUT_S
from tests.daytwo.play.player import DayTwoPlayer
from tests.dayone.pacing.parity import Measured, compare
from tests.weekone import verdicts as v1
from tests.weektwo import verdicts
from tests.weektwo import weekseven as w7
from tests.weektwo.rebased import Rebased, fired, rules39
from tests.weektwo.routes import FORTY_THREE_PUSH_ROUTES

pytestmark = [pytest.mark.playthrough, pytest.mark.timeout(PLAY_TIMEOUT_S)]
Route = tuple[str, DayTwoPlayer]
TURN_S, HOUR_S = 3628800, 3600
"""t_w1's instant (1008 h), and the hour each drain takes."""
PAST_EDGE_S = 3 * 24 * 3600
"""How long past a save the edge check plays on with nobody deciding: short of the next season's turn at 1176 h."""
LEFTOVERS = {StoreId("rime"): 24, StoreId("frost_left"): 168, StoreId("post_rime"): 24, StoreId("post_frost_left"): 150}
"""The Clear's four leftovers and their caps: the most a route can carry into the turn."""
DRAINED_CHIPS = (ChipId("frosted"), ChipId("rimed_post"))
DRAINED_CURES = frozenset({CardId("cover_beds"), CardId("n3_cover_beds"), CardId("bank_post"), CardId("n2_bank_post")})
"""The cards the routes' rules on the two drained chips tap (tests/weektwo/weeksix.py, FROST and POST)."""
ARRIVALS, OLD_CAP = StoreId("arrivals"), 40


@cache
def told() -> frozenset[TriggerId]:
    """The content's triggers whose outcome tells a moment (a story line)."""
    o = load_opening()
    return frozenset(TriggerId(t.id) for t in o.triggers if any(o.line_kinds.get(k) == "story" for k in t.outcome.line_keys))


def told_between(before: Save, after: Save, p: DayTwoPlayer) -> set[str]:
    """The triggers that tell a moment, fired between two saves of one play."""
    ids = [t.id for t in p.rules.triggers]
    return {str(i) for i, a, b in zip(ids, before.fired, after.fired) if b and not a and i in told()}


def told_after(save: Save, p: DayTwoPlayer) -> set[str]:
    """The triggers that tell a moment, fired in PAST_EDGE_S of `save` played on with nobody deciding."""
    return told_between(save, advance(save, p.rules, save.time + PAST_EDGE_S), p)


def drained_by(s: Save) -> int:
    """An hour past the turn, or past the save when it was written after the turn: a save past 1008 h gets W1 at load."""
    return max(s.time, TURN_S) + HOUR_S


def drained_rules(s: Save) -> list[Order]:
    return [o for o in s.orders if isinstance(o.then, TapCard) and o.then.card in DRAINED_CURES]


def banked(s: Save) -> Save:
    """`s` with the four leftovers at their caps, as on a route that left the Clear's chores undone."""
    return replace(s, stores=tuple(replace(x, segment=Segment(s.time, units(LEFTOVERS[x.store]), 0))
                                   if x.store in LEFTOVERS else x for x in s.stores))


def test_a_save_from_day_thirty_nines_end_loads_under_day_forty_three_and_plays_on(rebased_thirtynine: Rebased):
    r = rebased_thirtynine
    assert fired(r.before, rules39(), "t_x15"), "the replay under day thirty-nine's rules reached X15"
    assert all(fired(r.later, rules3(), t) for t in ("t_w1", "t_fish_again", "t_w2")), "the turn and its clock"
    assert not fired(r.later, rules3(), "t_b30"), "t_b30 waits on the way and A49, which nobody tapped"


def test_the_turn_drains_the_four_leftovers_inside_the_hour_and_neither_chip_shows_after(rebased_thirtynine: Rebased):
    r, rules = rebased_thirtynine, rules3()
    full = banked(r.loaded)
    assert all(value(full, rules, store, full.time) == units(cap) for store, cap in LEFTOVERS.items())
    for at in (advance(full, rules, drained_by(full)), advance(full, rules, r.later.time)):
        for store in LEFTOVERS:
            assert value(at, rules, store, at.time) == 0, (store, at.time)
        for chip in DRAINED_CHIPS:
            assert chip not in shown_chips(at, rules), (chip, at.time)


def test_the_rules_on_the_drained_chips_stay_and_fire_nothing(rebased_thirtynine: Rebased):
    r, rules = rebased_thirtynine, rules3()
    full = banked(r.loaded)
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


@pytest.mark.parametrize("fortythree_route", ["typical"], indirect=True)
def test_nothing_past_b30_tells_another_moment(fortythree_route: Route):
    """Played on three days from B30's visit with nobody deciding, no trigger with a story line fires: the end card is the
    last thing written. The control, read from the route's own play with no second play-on: between X15's visit and B30's
    the same reading tells day forty-three's moments."""
    _, p = fortythree_route
    assert told_after(p.save, p) == set()
    assert {"t_w1", "t_w2", "t_b30"} <= told_between(v1.exit_save(p, verdicts.THIRTY_NINE), p.save, p)


def test_every_chip_shown_in_day_forty_three_has_a_cure(fortythree_cures: list[str]):
    assert fortythree_cures == []


def test_the_babysitter_ends_level_across_day_forty_three(two_am_fortythree_run: tuple[Measured, Measured]):
    assert compare(*two_am_fortythree_run) == []
