"""Day thirty-seven's checks on its played routes (docs/design/weeks/week-six-plan.md, items 2, 4, 5 and 12; verdicts.py):
each push route plays from B26's visit to B27's, week six's second chapter and the edge of written content; X4, X6, SL43,
X5 and X7 land before B27, with five walks below counted won or lost; Lucy's two jobs are answered both ways across the
routes; every chip shown has a cure; the babysitter ends level with the whenever player; past B27 nothing in the content
tells another moment; and typical's save at day thirty-six's end, written under the rules without day thirty-seven,
loads under today's and plays on with nobody deciding. The bands and the rhythm are the readouts' and the shared band
checks'. Ids only (CLAUDE.md, "Never spoil the owner")."""
from functools import cache

import pytest

from ashfall_app.engine import AnswerOffer, Save, StoreId, TriggerId, advance, units, value
from ashfall_app.engine.loop.work import completions
from ashfall_app.rules.schema import load_opening
from tests.daythree.play.content import rules3
from tests.daytwo.conftest import PLAY_TIMEOUT_S
from tests.daytwo.play.player import DayTwoPlayer
from tests.dayone.pacing.parity import Measured, compare
from tests.weekone import verdicts as v1
from tests.weektwo import verdicts
from tests.weektwo import weeksix as w6
from tests.weektwo.rebased import Rebased, fired, rules36
from tests.weektwo.routes import THIRTY_SEVEN_PUSH_ROUTES

pytestmark = [pytest.mark.playthrough, pytest.mark.timeout(PLAY_TIMEOUT_S)]
Route = tuple[str, DayTwoPlayer]
PAST_EDGE_S = 3 * 24 * 3600
"""How long past a save the edge check plays on with nobody deciding: short of the next season's turn at 1008 h."""
SEAM_TRIPS = StoreId("seam_trips")
B27_WALKS = 5
"""B27's count of walks below (D-245)."""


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


def test_a_save_from_day_thirty_sixs_end_loads_under_day_thirty_seven_and_plays_on(rebased_thirtysix: Rebased):
    r = rebased_thirtysix
    assert fired(r.before, rules36(), "t_b26"), "the replay under day thirty-six's rules reached B26"
    assert all(fired(r.later, rules3(), t) for t in ("t_seams_open", "t_r3_12h")), "the region opened on lift_woken"
    assert not fired(r.later, rules3(), "t_b27"), "t_b27 waits on five walks below, which nobody took"


@pytest.mark.parametrize("thirtyseven_route", THIRTY_SEVEN_PUSH_ROUTES, indirect=True)
def test_the_route_plays_day_thirty_seven_to_b27(thirtyseven_route: Route):
    name, p = thirtyseven_route
    assert p.stop_beat() == "B27" and "B27" in p.seen_at, f"{name} saw B27"
    assert {"X4", "X6", "SL43", "X5", "X7"} <= set(p.landed_at), name
    assert value(p.save, p.rules, SEAM_TRIPS, p.save.time) >= units(B27_WALKS), name


def test_typical_and_sharp_answer_the_jobs_each_way():
    given = {(j, "no" if w6.JOB_NO.get(r) == j else "yes") for r in ("typical", "sharp") for j in w6.JOBS}
    assert {a for j, a in given if j == "j_pit_cover"} == {"yes", "no"}


@pytest.mark.parametrize("thirtyseven_route", ("typical", "sharp"), indirect=True)
def test_the_route_answers_lucys_jobs_its_way(thirtyseven_route: Route):
    name, p = thirtyseven_route
    given = {(str(v.offer), str(v.answer)) for _, _, v in p.decisions if isinstance(v, AnswerOffer)}
    for offer, answer in w6.jobs(name):
        if (str(offer), str(answer)) not in given:
            continue
        card = w6.LIFT_BELL if str(offer) == "j_lift_bell" else w6.PIT_COVER
        assert completions(p.save, p.rules, card) == (0 if str(answer).endswith("_no") else 1), (name, offer)
    assert any(o == "j_lift_bell" for o, _ in given), f"{name}: the first job showed in the chapter"


@pytest.mark.parametrize("thirtyseven_route", ["typical"], indirect=True)
def test_nothing_past_b27_tells_another_moment(thirtyseven_route: Route):
    """Played on three days from B27's visit with nobody deciding, no trigger with a story line fires: the end card is the
    last thing written. The control, read from the route's own play with no second play-on: between B26's visit and B27's
    the same reading tells day thirty-seven's moments."""
    _, p = thirtyseven_route
    assert told_after(p.save, p) == set()
    assert {"t_x4", "t_x6"} <= told_between(v1.exit_save(p, verdicts.THIRTY_SIX), p.save, p)


def test_every_chip_shown_in_day_thirty_seven_has_a_cure(thirtyseven_cures: list[str]):
    assert thirtyseven_cures == []


def test_the_babysitter_ends_level_across_day_thirty_seven(two_am_thirtyseven_run: tuple[Measured, Measured]):
    assert compare(*two_am_thirtyseven_run) == []
