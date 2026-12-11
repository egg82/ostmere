"""Day forty-five's checks on its played routes (docs/design/weeks/week-seven-plan.md, items 6, 7, 9, 11 and 12;
verdicts.py): each push route plays from B31's visit to B32's, week seven's third chapter; W8, W9, SL49, W10 and A51
land before B32; the three join and the route's one of them works the deep pages; the old man's lane binds heat and the warm stones made are still there; the dry room is staged by its order card; Lucy's third
job is answered both ways across the routes; every chip shown has a cure; the babysitter ends level with the whenever
player; and typical's save at day forty-four's end, written under the rules without day forty-five, loads under today's
and plays on with nobody deciding. The bands and the rhythm are the readouts' and the shared band checks'. The edge check
is day forty-six's. Ids only (CLAUDE.md, "Never spoil the owner")."""
import pytest

from ashfall_app.engine import AnswerOffer, CardId, StoreId, flatten_shares, value
from ashfall_app.engine.loop.work import completions
from ashfall_app.engine.mixes.mixruns import running_town_mix
from tests.daythree.play.content import rules3
from tests.daytwo.conftest import PLAY_TIMEOUT_S
from tests.daytwo.play.player import DayTwoPlayer
from tests.dayone.pacing.parity import Measured, compare
from tests.weektwo import weekseven as w7
from tests.weektwo.rebased import Rebased, fired, old_rules
from tests.weektwo.verdicts import PUSH

pytestmark = [pytest.mark.playthrough, pytest.mark.timeout(PLAY_TIMEOUT_S)]
FORTY_FIVE_PUSH_ROUTES = PUSH["fortyfive"]
Route = tuple[str, DayTwoPlayer]
SCRIBES = ("n31", "n32", "n33")


def answered(p: DayTwoPlayer, offer: str) -> str | None:
    return next((str(v.answer) for _, _, v in p.decisions if isinstance(v, AnswerOffer) and str(v.offer) == offer), None)


def test_a_save_from_day_forty_fours_end_loads_under_day_forty_five_and_plays_on(rebased_fortyfour: Rebased):
    r = rebased_fortyfour
    assert fired(r.before, old_rules("fortyfour"), "t_b31"), "the replay under day forty-four's rules reached B31"
    assert all(fired(r.later, rules3(), t) for t in ("t_held_open", "t_w8", "t_w9", "t_bedesman_floor")), \
        "B31's outcome and its clock"
    assert not fired(r.later, rules3(), "t_b32"), "t_b32 waits on A51, which nobody tapped"


@pytest.mark.parametrize("fortyfive_route", FORTY_FIVE_PUSH_ROUTES, indirect=True)
def test_the_route_plays_day_forty_five_to_b32(fortyfive_route: Route):
    name, p = fortyfive_route
    assert p.stop_beat() == "B32" and "B32" in p.seen_at, f"{name} saw B32"
    assert {"W8", "W9", "SL49", "W10", "A51"} <= set(p.landed_at), name
    assert completions(p.save, p.rules, w7.HOLD_SHUT) == 1, name


def test_the_route_tables_answer_the_third_job_both_ways():
    given = {str(a) for route in ("typical", "sharp") for _, a in w7.week_forty_five(route).asks}
    assert given == {"j_page_shelf_yes", "j_page_shelf_no"}


@pytest.mark.parametrize("fortyfive_route", ["typical", "sharp"], indirect=True)
def test_the_route_answers_the_third_job_its_way(fortyfive_route: Route):
    """Each route gives its table's answer to the job, and a yes's one-off is done."""
    name, p = fortyfive_route
    for offer, want in w7.week_forty_five(name).asks:
        assert answered(p, str(offer)) == str(want), (name, offer)
        if str(want).endswith("_yes"):
            assert completions(p.save, p.rules, w7.PAGE_SHELF) == 1, name


@pytest.mark.parametrize("fortyfive_route", ["typical"], indirect=True)
def test_the_three_join_and_the_routes_one_works_the_pages(fortyfive_route: Route):
    """The three are in the town; typical's sorter (n31) is the one left on the deep pages. Each joins on its own pages
    card (the join's card), so all three sort from the join, sharing the pages in store, until the route's next visit
    takes the other two off; from then the pages that come in are n31's alone. That lead grows after B32 and is read at
    B33 (day forty-six's test_typicals_sorter_leads_the_count_b33_reads)."""
    _, p = fortyfive_route
    done = {lane: completions(p.save, p.rules, CardId(f"{lane}_sort_pages")) for lane in SCRIBES}
    mix = running_town_mix(p.save, p.rules)
    assert mix is not None
    shares = {str(s.card): s.share_bp for s in flatten_shares(p.save.mixes, mix.id)}
    assert {lane: shares.get(f"{lane}_sort_pages", 0) > 0 for lane in SCRIBES} == \
        {"n31": True, "n32": False, "n33": False}, shares
    assert done["n31"] >= max(done["n32"], done["n33"]) > 0, done


@pytest.mark.parametrize("fortyfive_route", ["typical"], indirect=True)
def test_held_heat_is_bound_and_kept(fortyfive_route: Route):
    """The old man's lane binds heat, and with nothing drawing them yet the warm stones made are still there."""
    _, p = fortyfive_route
    assert completions(p.save, p.rules, CardId("n26_bind_heat")) >= 1
    assert value(p.save, p.rules, StoreId("warm_stones"), p.save.time) > 0


@pytest.mark.parametrize("fortyfive_route", ["typical"], indirect=True)
def test_the_dry_room_is_staged_by_its_order_card(fortyfive_route: Route):
    _, p = fortyfive_route
    assert completions(p.save, p.rules, w7.SCRIPTORIUM) >= 1


def test_every_chip_shown_in_day_forty_five_has_a_cure(fortyfive_cures: list[str]):
    assert fortyfive_cures == []


def test_the_babysitter_ends_level_across_day_forty_five(two_am_fortyfive_run: tuple[Measured, Measured]):
    assert compare(*two_am_fortyfive_run) == []
