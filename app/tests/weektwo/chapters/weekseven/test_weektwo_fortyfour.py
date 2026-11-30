"""Day forty-four's checks on its played routes (docs/design/weeks/week-seven-plan.md, items 2, 4, 5, 10, 11 and 12;
verdicts.py): each push route plays from B30's visit to B31's, week seven's second chapter and the edge of written
content; W5, W4, W6, W7 and A50 land before B31, with the three tries done; O-hammer and Lucy's two jobs are answered
both ways across the routes; the tracker's lane is the one lane whose go-down card is held back; every chip shown has a
cure; the babysitter ends level with the whenever player; past B31 nothing in the content tells another moment; and
typical's save at day forty-three's end, written under the rules without day forty-four, loads under today's and plays on
with nobody deciding. The bands and the rhythm are the readouts' and the shared band checks'. Ids only (CLAUDE.md,
"Never spoil the owner")."""
from functools import cache

import pytest

from ashfall_app.engine import AnswerOffer, AtLeast, CardId, Rules, Save, StoreValue, TriggerId, advance, value, view
from ashfall_app.engine.loop.work import completions
from ashfall_app.rules.schema import load_opening
from tests.daythree.play.content import rules3
from tests.daytwo.conftest import PLAY_TIMEOUT_S
from tests.daytwo.play.player import DayTwoPlayer
from tests.dayone.pacing.parity import Measured, compare
from tests.dayone.player.policy import cards
from tests.weekfive.reads import cast_lane
from tests.weekone import verdicts as v1
from tests.weektwo import verdicts
from tests.weektwo import weekseven as w7
from tests.weektwo.chapters.weekseven.pastedge import PastEdge
from tests.weektwo.rebased import Rebased, fired, rules43
from tests.weektwo.routes import FORTY_FOUR_PUSH_ROUTES, built_in_b

pytestmark = [pytest.mark.playthrough, pytest.mark.timeout(PLAY_TIMEOUT_S)]
Route = tuple[str, DayTwoPlayer]
PAST_EDGE_S = 3 * 24 * 3600
"""How long past a save the edge check plays on with nobody deciding: short of the next season's turn at 1176 h."""
ONE_OFFS = {"j_deep_rope_yes": w7.DEEP_ROPE, "j_forge_hood_yes": w7.FORGE_HOOD}


@cache
def told() -> frozenset[TriggerId]:
    """The content's triggers whose outcome tells a moment (a story line)."""
    o = load_opening()
    return frozenset(TriggerId(t.id) for t in o.triggers if any(o.line_kinds.get(k) == "story" for k in t.outcome.line_keys))


def told_between(before: Save, after: Save, rules: Rules) -> set[str]:
    """The triggers that tell a moment, fired between two saves of one play under `rules`."""
    ids = [t.id for t in rules.triggers]
    return {str(i) for i, a, b in zip(ids, before.fired, after.fired) if b and not a and i in told()}


EDGE_SLICES, EDGE_SHARD = 3, "fortyfour-typical-c"
"""The edge check's span in slices, one test each (the whole span in one test outran pytest's ceiling on CI), in a shard
of their own with typical's play built first there: beside the chapter's other typical tests they outran the job's 30
minutes."""
_edges: dict[int, tuple[DayTwoPlayer, PastEdge]] = {}


def past_edge(p: DayTwoPlayer) -> PastEdge:
    """`p`'s last save played on PAST_EDGE_S with nobody deciding, in EDGE_SLICES slices the slice tests of one play share."""
    if id(p) not in _edges:
        _edges[id(p)] = (p, PastEdge(p.save, lambda s, t: advance(s, p.rules, t), PAST_EDGE_S, EDGE_SLICES))
    return _edges[id(p)][1]


def answered(p: DayTwoPlayer, offer: str) -> str | None:
    return next((str(v.answer) for _, _, v in p.decisions if isinstance(v, AnswerOffer) and str(v.offer) == offer), None)


def test_a_save_from_day_forty_threes_end_loads_under_day_forty_four_and_plays_on(rebased_fortythree: Rebased):
    r = rebased_fortythree
    assert fired(r.before, rules43(), "t_b30"), "the replay under day forty-three's rules reached B30"
    assert all(fired(r.later, rules3(), t) for t in ("t_deep_open", "t_w5", "t_stew_salt")), "B30's outcome and its clock"
    assert not fired(r.later, rules3(), "t_b31"), "t_b31 waits on the tries and A50, which nobody tapped"


@pytest.mark.parametrize("fortyfour_route", [*built_in_b("fortyfour", FORTY_FOUR_PUSH_ROUTES), pytest.param(
    "typical", id="typical-c", marks=pytest.mark.weektwo_shard(EDGE_SHARD))], indirect=True)
def test_the_route_plays_day_forty_four_to_b31(fortyfour_route: Route):
    name, p = fortyfour_route
    assert p.stop_beat() == "B31" and "B31" in p.seen_at, f"{name} saw B31"
    assert {"W5", "W4", "W6", "W7", "A50"} <= set(p.landed_at), name
    assert completions(p.save, p.rules, w7.TRY_HOLD) == 3 and completions(p.save, p.rules, w7.ASK_OLD_MAN) == 1, name


def due_look(p: DayTwoPlayer, card: CardId) -> Save | None:
    """The save at the first look of the play at which `card`'s requires all hold; None if none did."""
    needs = next(c for c in p.rules.cards if c.id == card).requires
    for save, _ in p.history:
        if all(isinstance(n, AtLeast) and isinstance(n.subject, StoreValue)
               and value(save, p.rules, n.subject.store, save.time) >= n.value for n in needs):
            return save
    return None


@pytest.mark.parametrize("fortyfour_route", ["typical"], indirect=True)
def test_the_tries_are_done_when_the_asks_countdown_ends(fortyfour_route: Route):
    """At the first look once A50's countdown has ended, the three tries are done (W7 has shown A50): the player is never
    left waiting on ore for a try after the morning the story set."""
    _, p = fortyfour_route
    save = due_look(p, w7.ASK_OLD_MAN)
    assert save is not None, "A50 never came due in the play"
    assert completions(save, p.rules, w7.TRY_HOLD) == 3


def test_the_route_tables_answer_the_hammer_and_the_jobs_both_ways():
    given = {str(a) for route in ("typical", "sharp")
             for _, a in (*w7.week_forty_four(route).arrivals, *w7.week_forty_four(route).asks)}
    assert {"o_hammer_food", "o_hammer_build", "j_forge_hood_yes", "j_forge_hood_no"} <= given


@pytest.mark.parametrize("fortyfour_route", ["typical", "sharp"], indirect=True)
def test_the_route_answers_the_hammer_and_the_jobs_its_way(fortyfour_route: Route):
    """Each route gives its table's answer to O-hammer and to each job, and a yes's one-off is done."""
    name, p = fortyfour_route
    week = w7.week_forty_four(name)
    for offer, want in (*week.arrivals, *week.asks):
        assert answered(p, str(offer)) == str(want), (name, offer)
        if str(want) in ONE_OFFS:
            assert completions(p.save, p.rules, ONE_OFFS[str(want)]) == 1, (name, want)


@pytest.mark.parametrize("fortyfour_route", FORTY_FOUR_PUSH_ROUTES, indirect=True)
def test_only_the_trackers_lane_has_its_go_down_card_held_back(fortyfour_route: Route):
    """The tracker said they will not go down again: on the save that cast them, their lane's card waits on its own lane's
    feature and every other candidate's card is free of it (D-265)."""
    name, p = fortyfour_route
    tracker = cast_lane(p.save, p.rules, "tracker")
    assert tracker is not None, name
    shown = cards(view(p.save, p.rules))
    held = {str(c) for c, info in shown.items()
            if str(c).endswith("_go_down") and info.blocker is not None and "tracker_" in repr(info.blocker.condition)}
    assert f"{tracker}_go_down" in held, name
    assert held == {f"{tracker}_go_down"}, name


@pytest.mark.parametrize("fortyfour_route", ["typical", "sharp", "whenever"], indirect=True)
def test_the_lanes_sent_walk_with_the_hands(fortyfour_route: Route):
    """Each lane the route sends ran its go-down card (a card on a crew member's own lane never runs), and the deep walks
    were walked."""
    name, p = fortyfour_route
    sent = [lane for _, lanes in w7.SENT if (lane := lanes.get(name)) is not None]
    assert sent and completions(p.save, p.rules, w7.WALK_DEEP) >= 1, name
    assert [lane for lane in sent if completions(p.save, p.rules, CardId(f"{lane}_go_down")) < 1] == [], name


@pytest.mark.weektwo_shard(EDGE_SHARD)
@pytest.mark.parametrize("edge_slice", range(1, EDGE_SLICES + 1))
@pytest.mark.parametrize("fortyfour_route", ["typical"], indirect=True)
def test_nothing_past_b31_tells_another_moment(fortyfour_route: Route, edge_slice: int):
    """Played on three days from B31's visit with nobody deciding, no trigger with a story line fires: the end card is the
    last thing written. One slice of the three days a test (past_edge). The control, read from the route's own play with
    no second play-on: between B30's visit and B31's the same reading tells day forty-four's moments."""
    _, p = fortyfour_route
    edge = past_edge(p)
    assert told_between(edge.end(edge_slice - 1), edge.end(edge_slice), p.rules) == set(), edge_slice
    assert {"t_w5", "t_w7", "t_b31"} <= told_between(v1.exit_save(p, verdicts.FORTY_THREE), p.save, p.rules)


def test_every_chip_shown_in_day_forty_four_has_a_cure(fortyfour_cures: list[str]):
    assert fortyfour_cures == []


def test_the_babysitter_ends_level_across_day_forty_four(two_am_fortyfour_run: tuple[Measured, Measured]):
    assert compare(*two_am_fortyfour_run) == []
