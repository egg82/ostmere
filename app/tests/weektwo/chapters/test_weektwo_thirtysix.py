"""Day thirty-six's checks on its played routes (docs/design/weeks/week-six-plan.md, items 1, 3 and 12; verdicts.py): each
push route plays from Y15's visit to B26's, week six's first chapter and the edge of written content; X1, X2, X3, the six
stages of the cage and A45 land before B26; every chip shown has a cure; the babysitter
ends level with the whenever player; past B26 nothing in the content tells another moment; and typical's save at day
thirty-three's end, written under the rules without day thirty-six, loads under today's and plays on with nobody
deciding: the turn drains both of the last season's leftovers inside the hour, neither chip shows after, the rules
written on them stay and fire nothing, and the frost's order cards are not offered. The bands and the rhythm are the
readouts' and the shared band checks'. Ids only (CLAUDE.md, "Never spoil the owner")."""
from dataclasses import replace
from functools import cache

import pytest

from ashfall_app.engine import CardId, ChipId, Order, Save, Segment, StoreId, TapCard, TriggerId, Unlock, UnlockKind, advance, units, value
from ashfall_app.engine.loop.work import completions
from ashfall_app.engine.unlocks.gates import shown_chips
from ashfall_app.rules.schema import load_opening
from tests.daythree.play.content import rules3
from tests.daytwo.conftest import PLAY_TIMEOUT_S
from tests.daytwo.play.player import DayTwoPlayer
from tests.dayone.pacing.parity import Measured, compare
from tests.rules.play.playthrough import offering
from tests.weekone import verdicts as v1
from tests.weektwo import verdicts
from tests.weektwo import weeksix as w6
from tests.weektwo.rebased import Rebased, fired, rules33
from tests.weektwo.routes import THIRTY_SIX_PUSH_ROUTES

pytestmark = [pytest.mark.playthrough, pytest.mark.timeout(PLAY_TIMEOUT_S)]
Route = tuple[str, DayTwoPlayer]
TURN_S, HOUR_S = 3024000, 3600
"""t_x1's instant (840 h), and the hour each drain takes."""
LEFTOVERS = ((StoreId("roof_ash"), ChipId("ash_laden")), (StoreId("road_ash"), ChipId("drifted")))
LEFTOVER_CAP = 48
"""Both leftover stores' cap: the most a route can carry into the turn."""
DRAINED_CURES = frozenset({CardId("clear_roofs"), CardId("n2_clear_roofs"), CardId("clear_track")})
"""The cards the routes' rules on the two drained chips tap (tests/weektwo/weekfive.py, ROOFS and TRACK_CHIP)."""
PAST_EDGE_S = 3 * 24 * 3600
"""How long past a save the edge check plays on with nobody deciding: short of the next season's turn at 1008 h."""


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
    """An hour past the turn, or past the save when it was written after the turn: a save past 840 h gets X1 at load."""
    return max(s.time, TURN_S) + HOUR_S


def drained_rules(s: Save) -> list[Order]:
    return [o for o in s.orders if isinstance(o.then, TapCard) and o.then.card in DRAINED_CURES]


def test_a_save_from_day_thirty_threes_end_loads_under_day_thirty_six_and_plays_on(rebased_thirtythree: Rebased):
    r = rebased_thirtythree
    assert fired(r.before, rules33(), "t_y15"), "the replay under day thirty-three's rules reached Y15"
    assert all(fired(r.later, rules3(), t) for t in ("t_x1", "t_fiddle_wrapped", "t_x2")), "the turn and its clock"
    assert not fired(r.later, rules3(), "t_b26"), "t_b26 waits on the cage and A45, which nobody tapped"


def banked(s: Save) -> Save:
    """`s` with both leftovers at their caps, as on a route that left both chores undone: typical's are near empty."""
    full = {store for store, _ in LEFTOVERS}
    return replace(s, stores=tuple(replace(x, segment=Segment(s.time, units(LEFTOVER_CAP), 0)) if x.store in full else x
                                   for x in s.stores))


def test_the_turn_drains_both_leftovers_inside_the_hour_and_neither_chip_shows_after(rebased_thirtythree: Rebased):
    r, rules = rebased_thirtythree, rules3()
    full = banked(r.loaded)
    assert all(value(full, rules, store, full.time) == units(LEFTOVER_CAP) for store, _ in LEFTOVERS)
    for at in (advance(full, rules, drained_by(full)), advance(full, rules, r.later.time)):
        for store, chip in LEFTOVERS:
            assert value(at, rules, store, at.time) == 0, (store, at.time)
            assert chip not in shown_chips(at, rules), (chip, at.time)


def test_the_rules_on_the_drained_chips_stay_and_fire_nothing(rebased_thirtythree: Rebased):
    r, rules = rebased_thirtythree, rules3()
    full = banked(r.loaded)
    kept = drained_rules(full)
    assert kept, "typical wrote a rule on a drained chip in week five (the control)"
    drained = advance(full, rules, drained_by(full))
    later = advance(full, rules, r.later.time)
    assert drained_rules(later) == kept
    assert [completions(later, rules, c) for c in sorted(DRAINED_CURES)] == \
        [completions(drained, rules, c) for c in sorted(DRAINED_CURES)]


def test_the_frosts_order_cards_are_not_offered_and_a_field_less_copy_is(rebased_thirtythree: Rebased):
    later = rebased_thirtythree.later

    def held(kind: str, id_: str) -> bool:
        return Unlock(UnlockKind(kind), id_) in later.unlocked

    cards = [c for c in load_opening().order_cards if c.chip == "frosted"]
    assert cards and not any(offering(c, held) for c in cards)
    assert all(offering(c.model_copy(update={"offered_until": None}), held) for c in cards)


@pytest.mark.parametrize("thirtysix_route", THIRTY_SIX_PUSH_ROUTES, indirect=True)
def test_the_route_plays_day_thirty_six_to_b26(thirtysix_route: Route):
    name, p = thirtysix_route
    assert p.stop_beat() == "B26" and "B26" in p.seen_at, f"{name} saw B26"
    assert {"X1", "SL42", "X2", "X3", "A45"} <= set(p.landed_at), name
    assert completions(p.save, p.rules, w6.LIFT) == 6 and completions(p.save, p.rules, w6.WAKE_LIFT) == 1, name


@pytest.mark.parametrize("thirtysix_route", ["typical"], indirect=True)
def test_nothing_past_b26_tells_another_moment(thirtysix_route: Route):
    """Played on three days from B26's visit with nobody deciding, no trigger with a story line fires: the end card is the
    last thing written. The control, read from the route's own play with no second play-on: between Y15's visit and B26's
    the same reading tells day thirty-six's moments."""
    _, p = thirtysix_route
    assert told_after(p.save, p) == set()
    assert {"t_x1", "t_x2"} <= told_between(v1.exit_save(p, verdicts.THIRTY_THREE), p.save, p)


def test_every_chip_shown_in_day_thirty_six_has_a_cure(thirtysix_cures: list[str]):
    assert thirtysix_cures == []


def test_the_babysitter_ends_level_across_day_thirty_six(two_am_thirtysix_run: tuple[Measured, Measured]):
    assert compare(*two_am_thirtysix_run) == []
