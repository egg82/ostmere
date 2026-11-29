"""Day fifty-two's checks on its played routes (docs/design/weeks/week-eight-plan.md, items 7 to 12; verdicts.py): each
push route plays from B35's visit to B36's, week eight's third chapter and the edge of written content; V8, V9, V10,
V11, V12 and A55 land before B36; the dig is dug by its order card; O-split and Lucy's two jobs are answered both ways
across the routes; every chip shown has a cure; the babysitter ends level with the whenever player; past B36 nothing in
the content tells another moment; and typical's save at day fifty-one's end, written under the rules without day
fifty-two, loads under today's and plays on with nobody deciding. The bands and the rhythm are the readouts' and the
shared band checks'. Ids only (CLAUDE.md, "Never spoil the owner")."""
from functools import cache

import pytest

from ashfall_app.engine import AnswerOffer, Save, TriggerId, advance
from ashfall_app.engine.loop.work import completions
from ashfall_app.rules.schema import load_opening
from tests.daythree.play.content import rules3
from tests.daytwo.conftest import PLAY_TIMEOUT_S
from tests.daytwo.play.player import DayTwoPlayer
from tests.dayone.pacing.parity import Measured, compare
from tests.weekone import verdicts as v1
from tests.weektwo import verdicts
from tests.weektwo import weekeight as w8
from tests.weektwo.rebased import Rebased, fired, rules51
from tests.weektwo.routes import FIFTY_TWO_PUSH_ROUTES

pytestmark = [pytest.mark.playthrough, pytest.mark.timeout(PLAY_TIMEOUT_S)]
Route = tuple[str, DayTwoPlayer]
PAST_EDGE_S = 3 * 24 * 3600
"""How long past a save the edge check plays on with nobody deciding: past B36 and the causeway's first stages, whose
beats no chapter yet writes."""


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


def test_a_save_from_day_fifty_ones_end_loads_under_day_fifty_two_and_plays_on(rebased_fiftyone: Rebased):
    r = rebased_fiftyone
    assert fired(r.before, rules51(), "t_b35"), "the replay under day fifty-one's rules reached B35"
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


@pytest.mark.parametrize("fiftytwo_route", ["typical"], indirect=True)
def test_nothing_past_b36_tells_another_moment(fiftytwo_route: Route):
    """Played on three days from B36's visit with nobody deciding, no trigger with a story line fires: the end card is the
    last thing written. The control, read from the route's own play with no second play-on: between B35's visit and B36's
    the same reading tells day fifty-two's moments."""
    _, p = fiftytwo_route
    assert told_after(p.save, p) == set()
    assert {"t_v8", "t_v9", "t_b36"} <= told_between(v1.exit_save(p, verdicts.FIFTY_ONE), p.save, p)


def test_every_chip_shown_in_day_fifty_two_has_a_cure(fiftytwo_cures: list[str]):
    assert fiftytwo_cures == []


def test_the_babysitter_ends_level_across_day_fifty_two(two_am_fiftytwo_run: tuple[Measured, Measured]):
    assert compare(*two_am_fiftytwo_run) == []
