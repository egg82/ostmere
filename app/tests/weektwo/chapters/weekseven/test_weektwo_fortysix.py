"""Day forty-six's checks on its played routes (docs/design/weeks/week-seven-plan.md, items 7, 8, 9, 10, 11, 12 and 17;
verdicts.py): each push route plays from B32's visit to W16's at dusk 49, week seven's last chapter and the edge of
written content; W11, SL50, W12, W13, W14, A52, B33, O-fog and W15 land before W16; the scribe is cast on the lane each
route put on the deep pages; the burners' son's lane has left; the post's chip is warmed by the route's rule, by a lane on
typical and with held heat on sharp; O-fog and Lucy's last job are answered both ways across the routes; every chip shown
has a cure; the babysitter ends level with the whenever player; past W16 nothing in the content tells another moment; and
typical's save at day forty-five's end, written under the rules without day forty-six, loads under today's and plays on
with nobody deciding. The bands and the rhythm are the readouts' and the shared band checks'. Ids only (CLAUDE.md, "Never
spoil the owner")."""
from functools import cache

import pytest

from ashfall_app.engine import AnswerOffer, CardId, FeatureId, Rules, Save, TriggerId, Unlock, UnlockKind, advance
from ashfall_app.engine.loop.work import completions
from ashfall_app.engine.people.gone import is_left
from ashfall_app.engine.core.ids import LaneId
from ashfall_app.rules.schema import load_opening
from tests.daythree.play.content import rules3
from tests.daytwo.conftest import PLAY_TIMEOUT_S
from tests.daytwo.play.player import DayTwoPlayer
from tests.dayone.pacing.parity import Measured, compare
from tests.weekone import verdicts as v1
from tests.weektwo import verdicts
from tests.weektwo import weekseven as w7
from tests.weektwo.chapters.weekseven.pastedge import PastEdge
from tests.weektwo.rebased import Rebased, fired, rules45
from tests.weektwo.routes import FORTY_SIX_PUSH_ROUTES

pytestmark = [pytest.mark.playthrough, pytest.mark.timeout(PLAY_TIMEOUT_S)]
Route = tuple[str, DayTwoPlayer]
PAST_EDGE_S = 3 * 24 * 3600
"""How long past a save the edge check plays on with nobody deciding: past dusk 49 and over week eight's turn at 1176 h,
which no chapter yet writes."""


@cache
def told() -> frozenset[TriggerId]:
    """The content's triggers whose outcome tells a moment (a story line)."""
    o = load_opening()
    return frozenset(TriggerId(t.id) for t in o.triggers if any(o.line_kinds.get(k) == "story" for k in t.outcome.line_keys))


def told_between(before: Save, after: Save, rules: Rules) -> set[str]:
    """The triggers that tell a moment, fired between two saves of one play under `rules`."""
    ids = [t.id for t in rules.triggers]
    return {str(i) for i, a, b in zip(ids, before.fired, after.fired) if b and not a and i in told()}


EDGE_SLICES, EDGE_SHARD = 3, "fortysix-typical-c"
"""The edge check's span in slices, one test each (the whole span in one test outran pytest's ceiling on CI), in a shard
of their own: day forty-four's, beside that chapter's other typical tests, came to about 19 minutes together on nightly
46532153480's figures, against the 12 a job is planned to (tools/saves_plan.py TARGET_S)."""
_edges: dict[int, tuple[DayTwoPlayer, PastEdge]] = {}


def past_edge(p: DayTwoPlayer) -> PastEdge:
    """`p`'s last save played on PAST_EDGE_S with nobody deciding, in EDGE_SLICES slices the slice tests of one play share."""
    if id(p) not in _edges:
        _edges[id(p)] = (p, PastEdge(p.save, lambda s, t: advance(s, p.rules, t), PAST_EDGE_S, EDGE_SLICES))
    return _edges[id(p)][1]


def answered(p: DayTwoPlayer, offer: str) -> str | None:
    return next((str(v.answer) for _, _, v in p.decisions if isinstance(v, AnswerOffer) and str(v.offer) == offer), None)


def test_a_save_from_day_forty_fives_end_loads_under_day_forty_six_and_plays_on(rebased_fortyfive: Rebased):
    r = rebased_fortyfive
    assert fired(r.before, rules45(), "t_b32"), "the replay under day forty-five's rules reached B32"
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


@pytest.mark.weektwo_shard(EDGE_SHARD)
@pytest.mark.parametrize("edge_slice", range(1, EDGE_SLICES + 1))
@pytest.mark.parametrize("fortysix_route", ["typical"], indirect=True)
def test_nothing_past_w16_tells_another_moment(fortysix_route: Route, edge_slice: int):
    """Played on three days from W16's visit with nobody deciding, no trigger with a story line fires: the end card is the
    last thing written. One slice of the three days a test (past_edge). The control, read from the route's own play with
    no second play-on: between B32's visit and W16's the same reading tells day forty-six's moments."""
    _, p = fortysix_route
    edge = past_edge(p)
    assert told_between(edge.end(edge_slice - 1), edge.end(edge_slice), p.rules) == set(), edge_slice
    assert {"t_w11", "t_b33", "t_w16"} <= told_between(v1.exit_save(p, verdicts.FORTY_FIVE), p.save, p.rules)


def test_every_chip_shown_in_day_forty_six_has_a_cure(fortysix_cures: list[str]):
    assert fortysix_cures == []


def test_the_babysitter_ends_level_across_day_forty_six(two_am_fortysix_run: tuple[Measured, Measured]):
    assert compare(*two_am_fortysix_run) == []
