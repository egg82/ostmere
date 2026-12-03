"""Day fifty-one's checks on its played routes (docs/design/weeks/week-eight-plan.md, items 5, 6, 7 and 10; verdicts.py):
each push route plays from B34's visit to B35's, week eight's second chapter; V4, V5, SL52, V6, V7 and A54 land before
B35; the camp is built by its order card; the carrier joins without his own split; the raid is fought from the camp's
third stage; Lucy's job is answered both ways across the routes; every chip shown has a cure; the babysitter ends level
with the whenever player; and typical's save at day fifty's end, written under the rules without day fifty-one, loads
under today's and plays on with nobody deciding. The bands and the rhythm are the readouts' and the shared band checks'.
The edge check is day fifty-two's. Ids only (CLAUDE.md, "Never spoil the owner")."""
import pytest

from ashfall_app.engine import AnswerOffer, StoreId, units, value
from ashfall_app.engine.loop.work import completions
from tests.daythree.play.content import rules3
from tests.daytwo.conftest import PLAY_TIMEOUT_S
from tests.daytwo.play.player import DayTwoPlayer
from tests.dayone.pacing.parity import Measured, compare
from tests.weektwo import weekeight as w8
from tests.weektwo.rebased import Rebased, fired, old_rules
from tests.weektwo.verdicts import PUSH

pytestmark = [pytest.mark.playthrough, pytest.mark.timeout(PLAY_TIMEOUT_S)]
FIFTY_ONE_PUSH_ROUTES = PUSH["fiftyone"]
Route = tuple[str, DayTwoPlayer]
def answered(p: DayTwoPlayer, offer: str) -> str | None:
    return next((str(v.answer) for _, _, v in p.decisions if isinstance(v, AnswerOffer) and str(v.offer) == offer), None)


def items(p: DayTwoPlayer, store: str) -> float:
    return value(p.save, p.rules, StoreId(store), p.save.time) / units(1)


def test_a_save_from_day_fiftys_end_loads_under_day_fifty_one_and_plays_on(rebased_fifty: Rebased):
    r = rebased_fifty
    assert fired(r.before, old_rules("fifty"), "t_b34"), "the replay under day fifty's rules reached B34"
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


def test_every_chip_shown_in_day_fifty_one_has_a_cure(fiftyone_cures: list[str]):
    assert fiftyone_cures == []


def test_the_babysitter_ends_level_across_day_fifty_one(two_am_fiftyone_run: tuple[Measured, Measured]):
    assert compare(*two_am_fiftyone_run) == []
