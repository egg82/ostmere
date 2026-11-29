"""Day fifty-one's checks on its played routes (docs/design/weeks/week-eight-plan.md, items 5, 6, 7 and 10; verdicts.py):
each push route plays from B34's visit to B35's, week eight's second chapter and the edge of written content; V4, V5,
SL52, V6, V7 and A54 land before B35; the camp is built by its order card; the carrier joins without his own split; the
raid is fought from the camp's third stage; Lucy's job is answered both ways across the routes; every chip shown has a
cure; the babysitter ends level with the whenever player; past B35 nothing in the content tells another moment; and
typical's save at day fifty's end, written under the rules without day fifty-one, loads under today's and plays on with
nobody deciding. The bands and the rhythm are the readouts' and the shared band checks'. Ids only (CLAUDE.md, "Never
spoil the owner")."""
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
from tests.weektwo import weekeight as w8
from tests.weektwo.rebased import Rebased, fired, rules50
from tests.weektwo.routes import FIFTY_ONE_PUSH_ROUTES

pytestmark = [pytest.mark.playthrough, pytest.mark.timeout(PLAY_TIMEOUT_S)]
Route = tuple[str, DayTwoPlayer]
PAST_EDGE_S = 3 * 24 * 3600
"""How long past a save the edge check plays on with nobody deciding: past B35 and the camp clock's first beats, which no
chapter yet writes."""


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


def answered(p: DayTwoPlayer, offer: str) -> str | None:
    return next((str(v.answer) for _, _, v in p.decisions if isinstance(v, AnswerOffer) and str(v.offer) == offer), None)


def items(p: DayTwoPlayer, store: str) -> float:
    return value(p.save, p.rules, StoreId(store), p.save.time) / units(1)


def test_a_save_from_day_fiftys_end_loads_under_day_fifty_one_and_plays_on(rebased_fifty: Rebased):
    r = rebased_fifty
    assert fired(r.before, rules50(), "t_b34"), "the replay under day fifty's rules reached B34"
    assert all(fired(r.later, rules3(), t) for t in ("t_v4", "t_v5")), "the chapter's clock runs from the load"
    assert not fired(r.later, rules3(), "t_b35"), "t_b35 waits on A54, which nobody tapped"


@pytest.mark.parametrize("fiftyone_route", FIFTY_ONE_PUSH_ROUTES, indirect=True)
def test_the_route_plays_day_fifty_one_to_b35(fiftyone_route: Route):
    name, p = fiftyone_route
    assert p.stop_beat() == "B35" and "B35" in p.seen_at, f"{name} saw B35"
    assert {"V4", "V5", "SL52", "V6", "V7", "A54"} <= set(p.landed_at), name
    assert completions(p.save, p.rules, w8.MINING_CAMP) == 6 and completions(p.save, p.rules, w8.GO_TO_ELDER) == 1, name


@pytest.mark.parametrize("fiftyone_route", FIFTY_ONE_PUSH_ROUTES, indirect=True)
def test_the_raid_is_fought_from_the_camps_third_stage(fiftyone_route: Route):
    """The raid fights once an hour from P9's third stage; a loss takes stone, so the losses never pass the fights."""
    name, p = fiftyone_route
    fought, lost = items(p, "camp_fought"), items(p, "camp_lost")
    assert fought >= 1 and lost <= fought, (name, fought, lost)


@pytest.mark.parametrize("fiftyone_route", ["typical"], indirect=True)
def test_the_carrier_joins_the_road_crew_without_his_own_split(fiftyone_route: Route):
    _, p = fiftyone_route
    assert next((ls.own_split for ls in p.save.lanes if str(ls.lane) == "n44"), None) is False


def test_the_route_tables_answer_the_job_both_ways():
    jobs = {str(a) for route in ("typical", "whenever") for _, a in w8.week_fifty_one(route).asks}
    assert jobs == {"j_camp_oven_yes", "j_camp_oven_no"}


@pytest.mark.parametrize("fiftyone_route", ["typical", "whenever"], indirect=True)
def test_the_route_answers_the_job_its_way(fiftyone_route: Route):
    """Each route gives its table's answer, and a yes's one-off is done."""
    name, p = fiftyone_route
    week = w8.week_fifty_one(name)
    for offer, want in week.asks:
        assert answered(p, str(offer)) == str(want), (name, offer)
    if any(str(a).endswith("_yes") for _, a in week.asks):
        assert completions(p.save, p.rules, w8.CAMP_OVEN) == 1, name


@pytest.mark.parametrize("fiftyone_route", ["typical"], indirect=True)
def test_nothing_past_b35_tells_another_moment(fiftyone_route: Route):
    """Played on three days from B35's visit with nobody deciding, no trigger with a story line fires: the end card is the
    last thing written. The control, read from the route's own play with no second play-on: between B34's visit and B35's
    the same reading tells day fifty-one's moments."""
    _, p = fiftyone_route
    assert told_after(p.save, p) == set()
    assert {"t_v4", "t_v5", "t_b35"} <= told_between(v1.exit_save(p, verdicts.FIFTY), p.save, p)


def test_every_chip_shown_in_day_fifty_one_has_a_cure(fiftyone_cures: list[str]):
    assert fiftyone_cures == []


def test_the_babysitter_ends_level_across_day_fifty_one(two_am_fiftyone_run: tuple[Measured, Measured]):
    assert compare(*two_am_fiftyone_run) == []
