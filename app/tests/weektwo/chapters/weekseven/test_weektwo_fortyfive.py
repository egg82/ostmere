"""Day forty-five's checks on its played routes (docs/design/weeks/week-seven-plan.md, items 6, 7, 9, 11 and 12;
verdicts.py): each push route plays from B31's visit to B32's, week seven's third chapter and the edge of written
content; W8, W9, SL49, W10 and A51 land before B32; the three join and the route's one of them works the deep pages;
the old man's lane binds heat and the warm stones made are still there; the dry room is staged by its order card; Lucy's third
job is answered both ways across the routes; every chip shown has a cure; the babysitter ends level with the whenever
player; past B32 nothing in the content tells another moment; and typical's save at day forty-four's end, written under
the rules without day forty-five, loads under today's and plays on with nobody deciding. The bands and the rhythm are the
readouts' and the shared band checks'. Ids only (CLAUDE.md, "Never spoil the owner")."""
from functools import cache

import pytest

from ashfall_app.engine import AnswerOffer, CardId, Save, StoreId, TriggerId, advance, value
from ashfall_app.engine.loop.work import completions
from ashfall_app.rules.schema import load_opening
from tests.daythree.play.content import rules3
from tests.daytwo.conftest import PLAY_TIMEOUT_S
from tests.daytwo.play.player import DayTwoPlayer
from tests.dayone.pacing.parity import Measured, compare
from tests.weekone import verdicts as v1
from tests.weektwo import verdicts
from tests.weektwo import weekseven as w7
from tests.weektwo.rebased import Rebased, fired, rules44
from tests.weektwo.routes import FORTY_FIVE_PUSH_ROUTES

pytestmark = [pytest.mark.playthrough, pytest.mark.timeout(PLAY_TIMEOUT_S)]
Route = tuple[str, DayTwoPlayer]
PAST_EDGE_S = 3 * 24 * 3600
"""How long past a save the edge check plays on with nobody deciding: short of the next season's turn at 1176 h."""
SCRIBES = ("n31", "n32", "n33")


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


def test_a_save_from_day_forty_fours_end_loads_under_day_forty_five_and_plays_on(rebased_fortyfour: Rebased):
    r = rebased_fortyfour
    assert fired(r.before, rules44(), "t_b31"), "the replay under day forty-four's rules reached B31"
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
    """The three are in the town; typical's sorter (n31) worked the deep pages and the other two did not, so the cast
    B33 reads has a count to read."""
    _, p = fortyfive_route
    done = {lane: completions(p.save, p.rules, CardId(f"{lane}_sort_pages")) for lane in SCRIBES}
    assert done["n31"] >= 1 and done["n32"] == done["n33"] == 0, done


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


@pytest.mark.parametrize("fortyfive_route", ["typical"], indirect=True)
def test_nothing_past_b32_tells_another_moment(fortyfive_route: Route):
    """Played on three days from B32's visit with nobody deciding, no trigger with a story line fires: the end card is the
    last thing written. The control, read from the route's own play with no second play-on: between B31's visit and B32's
    the same reading tells day forty-five's moments."""
    _, p = fortyfive_route
    assert told_after(p.save, p) == set()
    assert {"t_w8", "t_w10", "t_b32"} <= told_between(v1.exit_save(p, verdicts.FORTY_FOUR), p.save, p)


def test_every_chip_shown_in_day_forty_five_has_a_cure(fortyfive_cures: list[str]):
    assert fortyfive_cures == []


def test_the_babysitter_ends_level_across_day_forty_five(two_am_fortyfive_run: tuple[Measured, Measured]):
    assert compare(*two_am_fortyfive_run) == []
