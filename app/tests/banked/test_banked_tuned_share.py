"""The player's remembered share (tests/dayone/sinks.py, tuned_share) is only ever the answer the full search gives: on the
fixture chapter's mixed trip, whatever share was remembered, and on a monotone preview for every remembered share; and it
leaves room for a standing tap on another lane that takes the trip's supply."""
from dataclasses import replace

import pytest

from ashfall_app.engine import (
    BP, AfterTime, Amount, CardDef, CardId, CardShare, LaneDef, LaneId, Mix, MixId, Order, Rules, Save, SaveMix, SetOrders,
    SwitchMix, TapCard, Unlock, UnlockKind, advance, decide,
)
from ashfall_app.engine.read.view import ledger
from tests.banked.chapter import CHAPTER, GATHER, HOUR, RATE, WOOD, rules
from tests.banked.play import play, route
from tests.dayone.player import sinks
from tests.dayone.player.sinks import SINKS, TUNE_STEP_BP, Trip

H = 3600
STEP = TUNE_STEP_BP


@pytest.fixture(name="at")
def _at() -> tuple[Save, Trip]:
    p = play(((0, 3 * H),), SINKS["typical"], 3 * H)
    return p.save, CHAPTER.trips[0]


def fresh(save: Save, trip: Trip, top: int) -> int:
    sinks.TUNED.clear()
    return sinks.tuned_share(rules(), save, trip, None, top)


def test_a_remembered_share_never_changes_the_answer(at: tuple[Save, Trip]):
    save, trip = at
    tops = range(STEP, trip.share_bp + 1, 7 * STEP)
    answers = {top: fresh(save, trip, top) for top in tops}
    assert len(set(answers.values())) > 1, "the fixture's preview must stop the share somewhere, or it proves nothing"
    for top in tops:
        for remembered in range(0, trip.share_bp + 2 * STEP, STEP):
            sinks.TUNED[(trip.card, True)] = remembered
            assert sinks.tuned_share(rules(), save, trip, None, top) == answers[top], (top, remembered)


@pytest.mark.parametrize("edge", range(0, 9))
def testconfirmed_agrees_with_the_search_on_a_monotone_preview(edge: int):
    """`holds` true up to `edge` steps: every remembered share and top either goes to the full search or agrees with it."""
    def holds(share: int) -> bool:
        return share <= edge * STEP
    seen = 0
    for top in range(STEP, 8 * STEP + 1, STEP // 2):
        want = sinks.searched(top, holds)
        for last in (None, *range(0, 9 * STEP + 1, STEP // 2)):
            got = sinks.confirmed(last, top, holds)
            seen += got is not None
            assert got in (None, want), (edge, top, last)
    assert seen, "the shortcut never confirmed anything"


POT_LANE, POT, LONG = LaneId("pot"), CardId("pot"), CardId("long")


def with_pot() -> Rules:
    """The fixture's rules and a lane of its own holding a long card and a pot that takes wood, both open."""
    r = rules()
    pot = CardDef(POT, HOUR, lane=POT_LANE, inputs=(Amount(WOOD, RATE * HOUR),))
    long = CardDef(LONG, 100 * HOUR, lane=POT_LANE)
    return replace(r, cards=(*r.cards, pot, long), lanes=(*(r.lanes or ()), LaneDef(POT_LANE)),
                   opening=(*(r.opening or ()), *(Unlock(UnlockKind.CARD, str(c)) for c in (POT, LONG))))


def test_a_standing_tap_on_another_lane_that_takes_the_supply_shrinks_the_tuned_share():
    """The pot's order waits behind the long card, so the preview's lines do not show its draw; the trip is still
    tuned to leave room for it."""
    r = with_pot()
    p = route(r, ((0, 3 * H),), SINKS["typical"], 3 * H, CHAPTER, GATHER)
    busy = decide(p.save, r, p.save.time, TapCard(LONG))
    ordered = decide(busy, r, busy.time, SetOrders((*busy.orders, Order(AfterTime(0), TapCard(POT)))))
    trip = CHAPTER.trips[0]
    sinks.TUNED.clear()
    alone = sinks.tuned_share(r, busy, trip)
    sinks.TUNED.clear()
    beside = sinks.tuned_share(r, ordered, trip)
    assert sinks.standing_draw(r, sinks.preview_base(r, ordered), trip) > 0
    assert beside < alone, (alone, beside)


def test_a_line_the_preview_shows_starved_does_not_hold(at: tuple[Save, Trip]):
    """The trip alone in the mix drinks the wood dry and pauses on it: the preview's wood line nets 0 at any share, as
    its taker is paused, and shows starved. That is a red line to the player, so no share above the floor holds."""
    save, trip = at
    r = rules()
    alone = Mix(MixId("alone"), (CardShare(trip.card, BP),))
    dry = advance(decide(decide(save, r, save.time, SaveMix(alone)), r, save.time, SwitchMix(alone.id)), r, save.time + 4 * H)
    line = next(ln for ln in ledger(dry, r) if ln.store == WOOD)
    assert line.starved and line.net_per_hour == 0, line
    assert fresh(dry, trip, trip.share_bp) == STEP
