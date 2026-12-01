"""Day fifty-three's checks on its played routes (docs/design/weeks/week-eight-plan.md, items 12, 13 and 19; verdicts.py):
each push route plays from B36's visit to V16's, week eight's last chapter, its night list and the edge of written
content; V13, SL54, V14, SB-face, O-price, A56, B37 and V15 land before V16; the causeway is laid by its order card; every
route answers O-price, both ways across the routes, and keeps its answer's feature; every chip shown has a cure; the
babysitter ends level with the whenever player; past V16 nothing in the content tells another moment; and typical's save
at day fifty-two's end, written under the rules without day fifty-three, loads under today's and plays on with nobody
deciding. The bands and the rhythm are the readouts' and the shared band checks'. Ids only (CLAUDE.md, "Never spoil the
owner")."""
from functools import cache

import pytest

from ashfall_app.engine import AnswerOffer, FeatureId, Rules, Save, TriggerId, Unlock, UnlockKind, advance
from ashfall_app.engine.loop.work import completions
from ashfall_app.rules.schema import load_opening
from tests.daythree.play.content import rules3
from tests.daytwo.conftest import PLAY_TIMEOUT_S
from tests.daytwo.play.player import DayTwoPlayer
from tests.dayone.pacing.parity import Measured, compare
from tests.weekfive.policy import by_route
from tests.weekone import verdicts as v1
from tests.weektwo import verdicts
from tests.weektwo import weekeight as w8
from tests.weektwo.chapters.weekeight.pastedge import PastEdge
from tests.weektwo.rebased import Rebased, fired, rules52
from tests.weektwo.routes import FIFTY_THREE_PUSH_ROUTES

pytestmark = [pytest.mark.playthrough, pytest.mark.timeout(PLAY_TIMEOUT_S)]
Route = tuple[str, DayTwoPlayer]
PAST_EDGE_S = 3 * 24 * 3600
"""How long past a save the edge check plays on with nobody deciding: past V16, dusk 56, and the next season's turn, which
no chapter yet writes."""
KEPT = {"o_price_ask": "price_asked", "o_price_stand": "price_stood"}
"""The feature each O-price answer keeps for the ending."""


@cache
def told() -> frozenset[TriggerId]:
    """The content's triggers whose outcome tells a moment (a story line)."""
    o = load_opening()
    return frozenset(TriggerId(t.id) for t in o.triggers if any(o.line_kinds.get(k) == "story" for k in t.outcome.line_keys))


def told_between(before: Save, after: Save, rules: Rules) -> set[str]:
    """The triggers that tell a moment, fired between two saves of one play under `rules`."""
    ids = [t.id for t in rules.triggers]
    return {str(i) for i, a, b in zip(ids, before.fired, after.fired) if b and not a and i in told()}


EDGE_SLICES, EDGE_SHARD = 3, "fiftythree-typical-c"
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


def test_a_save_from_day_fifty_twos_end_loads_under_day_fifty_three_and_plays_on(rebased_fiftytwo: Rebased):
    r = rebased_fiftytwo
    assert fired(r.before, rules52(), "t_b36"), "the replay under day fifty-two's rules reached B36"
    assert fired(r.later, rules3(), "t_layers_clock"), "the dig's clock runs from the load"
    assert not fired(r.later, rules3(), "t_b37"), "t_b37 waits on A56, which nobody tapped"


@pytest.mark.parametrize("fiftythree_route", FIFTY_THREE_PUSH_ROUTES, indirect=True)
def test_the_route_plays_day_fifty_three_to_v16(fiftythree_route: Route):
    name, p = fiftythree_route
    assert p.stop_beat() == "V16" and "V16" in p.seen_at, f"{name} saw V16"
    assert {"V13", "SL54", "V14", "SB-face", "O-price", "A56", "B37", "V15"} <= set(p.landed_at), name
    assert completions(p.save, p.rules, w8.CAUSEWAY) == 12 and completions(p.save, p.rules, w8.FAR_END) == 1, name


def test_the_route_table_answers_o_price_both_ways():
    assert {str(by_route(w8.PRICE.answers, r)) for r in FIFTY_THREE_PUSH_ROUTES} == set(KEPT)


@pytest.mark.parametrize("fiftythree_route", FIFTY_THREE_PUSH_ROUTES, indirect=True)
def test_every_route_answers_o_price_its_way_and_keeps_its_feature(fiftythree_route: Route):
    """No kind's rule answers the ending offer, so a route that met it and left it would hold neither feature."""
    name, p = fiftythree_route
    want = str(by_route(w8.PRICE.answers, name))
    assert answered(p, "o_price") == want, name
    held = {f for f in KEPT.values() if Unlock(UnlockKind.FEATURE, FeatureId(f)) in p.save.unlocked}
    assert held == {KEPT[want]}, name


@pytest.mark.weektwo_shard(EDGE_SHARD)
@pytest.mark.parametrize("edge_slice", range(1, EDGE_SLICES + 1))
@pytest.mark.parametrize("fiftythree_route", ["typical"], indirect=True)
def test_nothing_past_v16_tells_another_moment(fiftythree_route: Route, edge_slice: int):
    """Played on three days from V16's visit with nobody deciding, no trigger with a story line fires: the end card is the
    last thing written. One slice of the three days a test (past_edge). The control, read from the route's own play with
    no second play-on: between B36's visit and V16's the same reading tells day fifty-three's moments."""
    _, p = fiftythree_route
    edge = past_edge(p)
    assert told_between(edge.end(edge_slice - 1), edge.end(edge_slice), p.rules) == set(), edge_slice
    assert {"t_v13", "t_b37", "t_v16"} <= told_between(v1.exit_save(p, verdicts.FIFTY_TWO), p.save, p.rules)


def test_every_chip_shown_in_day_fifty_three_has_a_cure(fiftythree_cures: list[str]):
    assert fiftythree_cures == []


def test_the_babysitter_ends_level_across_day_fifty_three(two_am_fiftythree_run: tuple[Measured, Measured]):
    assert compare(*two_am_fiftythree_run) == []
