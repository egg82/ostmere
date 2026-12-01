"""Day fifty's checks on its played routes (docs/design/weeks/week-eight-plan.md, items 2, 3, 4 and 10; verdicts.py):
each push route plays from W16's visit to B34's, week eight's first chapter; V1, SL51, V2, V3 and A53 land before B34;
the last season's leftovers are spent; the snare line is laid by its order card; the fixed notable joins keeping her own
split; Lucy's job is answered both ways across the routes; every chip shown has a cure; the babysitter ends level with
the whenever player; and typical's save at day forty-six's end, written under the rules without day fifty, loads under
today's and plays on with nobody deciding. The bands and the rhythm are the readouts' and the shared band checks'. The
edge check is day fifty-one's. Ids only (CLAUDE.md, "Never spoil the owner")."""
import pytest

from ashfall_app.engine import AnswerOffer, StoreId, units, value, view
from ashfall_app.engine.loop.work import completions
from tests.daythree.play.content import rules3
from tests.daytwo.conftest import PLAY_TIMEOUT_S
from tests.daytwo.play.player import DayTwoPlayer
from tests.dayone.pacing.parity import Measured, compare
from tests.weektwo import weekeight as w8
from tests.weektwo.rebased import Rebased, fired, old_rules
from tests.weektwo.verdicts import PUSH

pytestmark = [pytest.mark.playthrough, pytest.mark.timeout(PLAY_TIMEOUT_S)]
FIFTY_PUSH_ROUTES = PUSH["fifty"]
Route = tuple[str, DayTwoPlayer]
LEFTOVERS = ("still_left", "damp_left", "film", "damp", "fish_rising")
"""The last season's two pools, its two chip stores and its pale fish, each spent by the turn's drains."""


def answered(p: DayTwoPlayer, offer: str) -> str | None:
    return next((str(v.answer) for _, _, v in p.decisions if isinstance(v, AnswerOffer) and str(v.offer) == offer), None)


def test_a_save_from_day_forty_sixs_end_loads_under_day_fifty_and_plays_on(rebased_fortysix: Rebased):
    r = rebased_fortysix
    assert fired(r.before, old_rules("fortysix"), "t_w16"), "the replay under day forty-six's rules reached W16"
    assert all(fired(r.later, rules3(), t) for t in ("t_v1", "t_v2")), "the turn and the snare line"
    assert not fired(r.later, rules3(), "t_b34"), "t_b34 waits on A53, which nobody tapped"


@pytest.mark.parametrize("fifty_route", FIFTY_PUSH_ROUTES, indirect=True)
def test_the_route_plays_day_fifty_to_b34(fifty_route: Route):
    name, p = fifty_route
    assert p.stop_beat() == "B34" and "B34" in p.seen_at, f"{name} saw B34"
    assert {"V1", "SL51", "V2", "V3", "A53"} <= set(p.landed_at), name
    assert completions(p.save, p.rules, w8.SNARE_LINE) == 4 and completions(p.save, p.rules, w8.WALK_THE_LINE) == 1, name


@pytest.mark.parametrize("fifty_route", FIFTY_PUSH_ROUTES, indirect=True)
def test_the_last_seasons_leftovers_are_spent(fifty_route: Route):
    """Each leftover drains on its own pool, the two chip stores once their pools stand at 0: a drain started while its
    pool still fed it would leave the store above 0 for good."""
    name, p = fifty_route
    left = {k: value(p.save, p.rules, StoreId(k), p.save.time) / units(1) for k in LEFTOVERS}
    assert left == dict.fromkeys(LEFTOVERS, 0), (name, left)


@pytest.mark.parametrize("fifty_route", ["typical"], indirect=True)
def test_the_notable_joins_keeping_her_own_split(fifty_route: Route):
    _, p = fifty_route
    assert {str(b.lane): b.own_split for b in view(p.save, p.rules).lanes}.get("n43") is True


def test_the_route_tables_answer_the_job_both_ways():
    jobs = {str(a) for route in ("typical", "sharp") for _, a in w8.week_fifty(route).asks}
    assert jobs == {"j_door_sacking_yes", "j_door_sacking_no"}


@pytest.mark.parametrize("fifty_route", ["typical", "sharp"], indirect=True)
def test_the_route_answers_the_job_its_way(fifty_route: Route):
    """Each route gives its table's answer, and a yes's one-off is done."""
    name, p = fifty_route
    week = w8.week_fifty(name)
    for offer, want in week.asks:
        assert answered(p, str(offer)) == str(want), (name, offer)
    if any(str(a).endswith("_yes") for _, a in week.asks):
        assert completions(p.save, p.rules, w8.DOOR_SACKING) == 1, name


def test_every_chip_shown_in_day_fifty_has_a_cure(fifty_cures: list[str]):
    assert fifty_cures == []


def test_the_babysitter_ends_level_across_day_fifty(two_am_fifty_run: tuple[Measured, Measured]):
    assert compare(*two_am_fifty_run) == []
