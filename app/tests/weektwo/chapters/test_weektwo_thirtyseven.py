"""Day thirty-seven's checks on its played routes (docs/design/weeks/week-six-plan.md, items 2, 4, 5 and 12; verdicts.py):
each push route plays from B26's visit to B27's, week six's second chapter; X4, X6, SL43, X5 and X7 land before B27,
with five walks below counted won or lost; Lucy's two jobs are answered both ways across the routes; every chip shown
has a cure, none opening before its chip; the babysitter ends level with the whenever player; and typical's save at
day thirty-six's end, written under the rules without day thirty-seven, loads under today's and plays on with nobody
deciding. The bands and the rhythm are the readouts' and the shared band checks'. The edge check is day thirty-eight's.
Ids only (CLAUDE.md, "Never spoil the owner")."""
import pytest

from ashfall_app.engine import AnswerOffer, StoreId, units, value
from ashfall_app.engine.loop.work import completions
from tests.daythree.play.content import rules3
from tests.daytwo.conftest import PLAY_TIMEOUT_S
from tests.daytwo.play.player import DayTwoPlayer
from tests.dayone.pacing.parity import Measured, compare
from tests.weekfive import spans
from tests.weektwo import weeksix as w6
from tests.weektwo.rebased import Rebased, fired, rules36
from tests.weektwo.routes import THIRTY_SEVEN_PUSH_ROUTES, built_in_b

pytestmark = [pytest.mark.playthrough, pytest.mark.timeout(PLAY_TIMEOUT_S)]
Route = tuple[str, DayTwoPlayer]
SEAM_TRIPS = StoreId("seam_trips")
B27_WALKS = 5
"""B27's count of walks below (D-245)."""


def test_a_save_from_day_thirty_sixs_end_loads_under_day_thirty_seven_and_plays_on(rebased_thirtysix: Rebased):
    r = rebased_thirtysix
    assert fired(r.before, rules36(), "t_b26"), "the replay under day thirty-six's rules reached B26"
    assert all(fired(r.later, rules3(), t) for t in ("t_seams_open", "t_r3_12h")), "the region opened on lift_woken"
    assert not fired(r.later, rules3(), "t_b27"), "t_b27 waits on five walks below, which nobody took"


@pytest.mark.parametrize("thirtyseven_route", built_in_b("thirtyseven", THIRTY_SEVEN_PUSH_ROUTES), indirect=True)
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
def test_no_cure_of_the_posts_chip_opens_before_it(thirtyseven_route: Route):
    """Week-six plan item 11: the second chore's cures, on the hands and the town's lanes, open no earlier than its chip."""
    _, p = thirtyseven_route
    pairs = [(w6.POST.chip, c) for c in spans.cures_of(p.rules, w6.POST.chip)]
    assert len(pairs) > 1, "the post's chip has cures on the hands and on the town's lanes"
    assert spans.cure_order((s for s, _ in p.history), pairs) == []


def test_every_chip_shown_in_day_thirty_seven_has_a_cure(thirtyseven_cures: list[str]):
    assert thirtyseven_cures == []


def test_the_babysitter_ends_level_across_day_thirty_seven(two_am_thirtyseven_run: tuple[Measured, Measured]):
    assert compare(*two_am_thirtyseven_run) == []
