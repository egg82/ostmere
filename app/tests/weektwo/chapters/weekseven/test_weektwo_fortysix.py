"""Day forty-six's checks on its played routes (docs/design/weeks/week-seven-plan.md, items 7, 8, 9, 10, 11, 12 and 17;
verdicts.py): each push route plays from B32's visit to W16's at dusk 49, week seven's last chapter; W11, SL50, W12,
W13, W14, A52, B33, O-fog and W15 land before W16; the scribe is cast on the lane each route put on the deep pages; the burners' son's lane has left; the post's chip is warmed by the route's rule, by a lane on
typical and with held heat on sharp; O-fog and Lucy's last job are answered both ways across the routes; every chip shown
has a cure; the babysitter ends level with the whenever player; and typical's save at day forty-five's end, written under
the rules without day forty-six, loads under today's and plays on with nobody deciding. The bands and the rhythm are the
readouts' and the shared band checks'. The edge check is day fifty's. Ids only (CLAUDE.md, "Never spoil the owner")."""
import pytest

from ashfall_app.engine import AnswerOffer, CardId, FeatureId, Unlock, UnlockKind
from ashfall_app.engine.loop.work import completions
from ashfall_app.engine.people.gone import is_left
from ashfall_app.engine.core.ids import LaneId
from tests.daythree.play.content import rules3
from tests.daytwo.conftest import PLAY_TIMEOUT_S
from tests.daytwo.play.player import DayTwoPlayer
from tests.dayone.pacing.parity import Measured, compare
from tests.weektwo import weekseven as w7
from tests.weektwo.rebased import Rebased, fired, old_rules
from tests.weektwo.verdicts import PUSH

pytestmark = [pytest.mark.playthrough, pytest.mark.timeout(PLAY_TIMEOUT_S)]
FORTY_SIX_PUSH_ROUTES = PUSH["fortysix"]
Route = tuple[str, DayTwoPlayer]
def answered(p: DayTwoPlayer, offer: str) -> str | None:
    return next((str(v.answer) for _, _, v in p.decisions if isinstance(v, AnswerOffer) and str(v.offer) == offer), None)


def test_a_save_from_day_forty_fives_end_loads_under_day_forty_six_and_plays_on(rebased_fortyfive: Rebased):
    r = rebased_fortyfive
    assert fired(r.before, old_rules("fortyfive"), "t_b32"), "the replay under day forty-five's rules reached B32"
    assert all(fired(r.later, rules3(), t) for t in ("t_cold_open", "t_w11")), "B32's outcome and its clock"
    assert not fired(r.later, rules3(), "t_b33"), "t_b33 waits on A52, which nobody tapped"


@pytest.mark.parametrize("fortysix_route", FORTY_SIX_PUSH_ROUTES, indirect=True)
def test_the_route_plays_day_forty_six_to_w16(fortysix_route: Route):
    name, p = fortysix_route
    assert p.stop_beat() == "W16" and "W16" in p.seen_at, f"{name} saw W16"
    assert {"W11", "SL50", "W12", "W13", "W14", "A52", "B33", "O-fog", "W15"} <= set(p.landed_at), name
    assert completions(p.save, p.rules, w7.READ_THE_MARK) == 1, name
    assert Unlock(UnlockKind.FEATURE, FeatureId("self_actualization")) in p.save.unlocked, f"{name}: B33's tier"


@pytest.mark.parametrize("fortysix_route", ["typical", "sharp", "whenever"], indirect=True)
def test_the_scribe_is_the_one_the_route_put_on_the_pages(fortysix_route: Route):
    """B33 casts from the three by their count of deep pages: each route put a different one on them (day forty-five's
    SORTER), so each casts a different lane, and never a lane the list leaves out."""
    name, p = fortysix_route
    cast = {lane for lane in ("n31", "n32", "n33") if Unlock(UnlockKind.FEATURE, FeatureId(f"scribe_{lane}")) in p.save.unlocked}
    assert cast == {w7.SORTER.lanes[name]}, (name, cast)


@pytest.mark.parametrize("fortysix_route", ["typical"], indirect=True)
def test_typicals_sorter_leads_the_count_b33_reads(fortysix_route: Route):
    """Typical's sorter (n31) is the earliest declared of the three, whom a tie casts too, so the test above cannot tell
    a count from a tie on typical: here n31's pages before B33 already outnumber the other two's at W16 (counts only
    grow), so the cast read a lead."""
    _, p = fortysix_route
    before = next(s for s, _ in reversed(p.history) if s.time < p.landed_at["B33"])
    lead = completions(before, p.rules, CardId("n31_sort_pages"))
    others = {lane: completions(p.save, p.rules, CardId(f"{lane}_sort_pages")) for lane in ("n32", "n33")}
    assert lead > max(others.values()), (lead, others)


@pytest.mark.parametrize("fortysix_route", ["typical"], indirect=True)
def test_the_burners_son_has_left(fortysix_route: Route):
    _, p = fortysix_route
    assert is_left(p.save, LaneId("n25")) and not is_left(p.save, LaneId("n24"))


@pytest.mark.parametrize("fortysix_route", ["typical", "sharp"], indirect=True)
def test_the_routes_rule_warms_the_post(fortysix_route: Route):
    """The rule each route writes at the post's chip runs its cure: a lane's fire on typical, held heat on sharp."""
    name, p = fortysix_route
    assert completions(p.save, p.rules, CardId(str(w7.POST[name].cure))) >= 1, name


def test_the_route_tables_answer_o_fog_and_the_last_job_both_ways():
    fog = {str(a) for route in ("typical", "sharp") for _, a in w7.week_forty_six(route).arrivals}
    jobs = {str(a) for route in ("typical", "sharp") for _, a in w7.week_forty_six(route).asks}
    assert fog == {"o_fog_food", "o_fog_build"} and jobs == {"j_post_wall_yes", "j_post_wall_no"}


@pytest.mark.parametrize("fortysix_route", ["typical", "sharp"], indirect=True)
def test_the_route_answers_o_fog_and_the_last_job_its_way(fortysix_route: Route):
    """Each route gives its table's answers, and a yes's one-off is done."""
    name, p = fortysix_route
    week = w7.week_forty_six(name)
    for offer, want in (*week.arrivals, *week.asks):
        assert answered(p, str(offer)) == str(want), (name, offer)
    if any(str(a).endswith("_yes") for _, a in week.asks):
        assert completions(p.save, p.rules, w7.POST_WALL) == 1, name


def test_every_chip_shown_in_day_forty_six_has_a_cure(fortysix_cures: list[str]):
    assert fortysix_cures == []


def test_the_babysitter_ends_level_across_day_forty_six(two_am_fortysix_run: tuple[Measured, Measured]):
    assert compare(*two_am_fortysix_run) == []
