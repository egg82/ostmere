"""Day fifty-two's checks on its played routes (docs/design/weeks/week-eight-plan.md, items 7 to 12; verdicts.py): each
push route plays from B35's visit to B36's, week eight's third chapter; V8, V9, V10, V11, V12 and A55 land before B36;
the dig is dug by its order card; O-split and Lucy's two jobs are answered both ways across the routes; every chip shown
has a cure; the babysitter ends level with the whenever player; and typical's save at day fifty-one's end, written under
the rules without day fifty-two, loads under today's and plays on with nobody deciding. The bands and the rhythm are the
readouts' and the shared band checks'. The edge check is day fifty-three's. Ids only (CLAUDE.md, "Never spoil the
owner")."""
import pytest

from ashfall_app.engine import AnswerOffer
from ashfall_app.engine.loop.work import completions
from tests.daythree.play.content import rules3
from tests.daytwo.conftest import PLAY_TIMEOUT_S
from tests.daytwo.play.player import DayTwoPlayer
from tests.dayone.pacing.parity import Measured, compare
from tests.weektwo import weekeight as w8
from tests.weektwo.rebased import Rebased, fired, old_rules
from tests.weektwo.verdicts import PUSH

pytestmark = [pytest.mark.playthrough, pytest.mark.timeout(PLAY_TIMEOUT_S)]
FIFTY_TWO_PUSH_ROUTES = PUSH["fiftytwo"]
Route = tuple[str, DayTwoPlayer]


def answered(p: DayTwoPlayer, offer: str) -> str | None:
    return next((str(v.answer) for _, _, v in p.decisions if isinstance(v, AnswerOffer) and str(v.offer) == offer), None)


def test_a_save_from_day_fifty_ones_end_loads_under_day_fifty_two_and_plays_on(rebased_fiftyone: Rebased):
    r = rebased_fiftyone
    assert fired(r.before, old_rules("fiftyone"), "t_b35"), "the replay under day fifty-one's rules reached B35"
    assert all(fired(r.later, rules3(), t) for t in ("t_v8", "t_v9")), "the trade's clock runs from the load"
    assert not fired(r.later, rules3(), "t_b36"), "t_b36 waits on A55, which nobody tapped"


@pytest.mark.parametrize("fiftytwo_route", FIFTY_TWO_PUSH_ROUTES, indirect=True)
def test_the_route_plays_day_fifty_two_to_b36(fiftytwo_route: Route):
    name, p = fiftytwo_route
    assert p.stop_beat() == "B36" and "B36" in p.seen_at, f"{name} saw B36"
    assert {"V8", "V9", "V10", "V11", "V12", "A55"} <= set(p.landed_at), name
    assert completions(p.save, p.rules, w8.DIG_HALL) == 6 and completions(p.save, p.rules, w8.INTO_THE_DIG) == 1, name


def test_the_route_tables_answer_the_offer_and_the_jobs_both_ways():
    weeks = [w8.week_fifty_two(route) for route in ("typical", "sharp", "whenever")]
    assert {str(a) for w in weeks for _, a in w.arrivals} == {"o_split_food", "o_split_build"}
    assert {str(a) for w in weeks for _, a in w.asks} == {"j_dig_ladder_yes", "j_dig_ladder_no", "j_flats_poles_yes",
                                                          "j_flats_poles_no"}


@pytest.mark.parametrize("fiftytwo_route", ["typical", "sharp"], indirect=True)
def test_the_route_answers_o_split_its_way(fiftytwo_route: Route):
    name, p = fiftytwo_route
    [(offer, want)] = w8.week_fifty_two(name).arrivals
    assert answered(p, str(offer)) == str(want), name


@pytest.mark.parametrize("fiftytwo_route", ["typical", "whenever"], indirect=True)
def test_the_route_answers_the_dig_job_its_way(fiftytwo_route: Route):
    """Each route gives its table's answer to the job that shows on every route before B36, and a yes's one-off is done."""
    name, p = fiftytwo_route
    [(offer, want), _] = w8.week_fifty_two(name).asks
    assert answered(p, str(offer)) == str(want), (name, offer)
    if str(want).endswith("_yes"):
        assert completions(p.save, p.rules, w8.DIG_LADDER) == 1, name


def test_every_chip_shown_in_day_fifty_two_has_a_cure(fiftytwo_cures: list[str]):
    assert fiftytwo_cures == []


@pytest.mark.xfail(strict=True, reason="the same staged-build lead as day eight's (test_weektwo_routes.py): the whenever "
                   "player's queue head, causeway (until 7), stalls with the hands idle and is never passed over, so A55's "
                   "into_the_dig waits behind it and lands 0.35 h after the babysitter's tap; every later store, xp and "
                   "waste row follows from that")
def test_the_babysitter_ends_level_across_day_fifty_two(two_am_fiftytwo_run: tuple[Measured, Measured]):
    assert compare(*two_am_fiftytwo_run) == []
