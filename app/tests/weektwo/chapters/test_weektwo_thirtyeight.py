"""Day thirty-eight's checks on its played routes (docs/design/weeks/week-six-plan.md, items 6, 9(a) and 12; verdicts.py):
each push route plays from B27's visit to B28's, week six's third chapter and the edge of written content; X8, X9, SL44,
O-steam, X10 and A47 land before B28, with the pipe begun on its order card; O-steam and Lucy's third job are answered
both ways across the routes; every chip shown has a cure; the babysitter ends level with the whenever player; past B28
nothing in the content tells another moment; and typical's save at day thirty-seven's end, written under the rules
without day thirty-eight, loads under today's and plays on with nobody deciding. The bands and the rhythm are the
readouts' and the shared band checks'. Ids only (CLAUDE.md, "Never spoil the owner")."""
from functools import cache

import pytest

from ashfall_app.engine import AnswerOffer, Save, StoreId, TriggerId, Unlock, UnlockKind, advance, units, value
from ashfall_app.engine.loop.work import completions
from ashfall_app.rules.schema import load_opening
from tests.daythree.play.content import rules3
from tests.daytwo.conftest import PLAY_TIMEOUT_S
from tests.daytwo.play.player import DayTwoPlayer
from tests.dayone.pacing.parity import Measured, compare
from tests.weekone import verdicts as v1
from tests.weektwo import verdicts
from tests.weektwo import weeksix as w6
from tests.weektwo.rebased import Rebased, fired, rules37
from tests.weektwo.routes import THIRTY_EIGHT_PUSH_ROUTES

pytestmark = [pytest.mark.playthrough, pytest.mark.timeout(PLAY_TIMEOUT_S)]
Route = tuple[str, DayTwoPlayer]
PAST_EDGE_S = 3 * 24 * 3600
"""How long past a save the edge check plays on with nobody deciding: short of the next season's turn at 1008 h."""
X10_WALKS = 6
"""X10's count of walks below, which shows A47."""
PAIR = (Unlock(UnlockKind.JOINED, "n27"), Unlock(UnlockKind.JOINED, "n28"))
"""O-steam's pair, who join on either answer."""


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


def test_a_save_from_day_thirty_sevens_end_loads_under_day_thirty_eight_and_plays_on(rebased_thirtyseven: Rebased):
    r = rebased_thirtyseven
    assert fired(r.before, rules37(), "t_b27"), "the replay under day thirty-seven's rules reached B27"
    assert all(fired(r.later, rules3(), t) for t in ("t_x8", "t_pipe_6h")), "the pipe's clock ran on from B27"
    assert not fired(r.later, rules3(), "t_b28"), "t_b28 waits on A47, which nobody tapped"


@pytest.mark.parametrize("thirtyeight_route", THIRTY_EIGHT_PUSH_ROUTES, indirect=True)
def test_the_route_plays_day_thirty_eight_to_b28(thirtyeight_route: Route):
    name, p = thirtyeight_route
    assert p.stop_beat() == "B28" and "B28" in p.seen_at, f"{name} saw B28"
    assert {"X8", "X9", "SL44", "O-steam", "X10", "A47"} <= set(p.landed_at), name
    assert value(p.save, p.rules, StoreId("seam_trips"), p.save.time) >= units(X10_WALKS), name
    assert completions(p.save, p.rules, w6.FORGE_PIPE) >= 1, f"{name}: the pipe's order card ran it"
    assert completions(p.save, p.rules, w6.INTO_GALLERY) == 1, name


def test_typical_and_sharp_answer_o_steam_and_the_trench_each_way():
    assert {str(w6.STEAM[r]) for r in ("typical", "sharp")} == {"o_steam_food", "o_steam_build"}
    assert {str(w6.trench(r)[1]) for r in ("typical", "sharp")} == {"j_trench_yes", "j_trench_no"}


@pytest.mark.parametrize("thirtyeight_route", ("typical", "sharp"), indirect=True)
def test_the_route_answers_o_steam_and_the_trench_its_way(thirtyeight_route: Route):
    name, p = thirtyeight_route
    given = {(str(v.offer), str(v.answer)) for _, _, v in p.decisions if isinstance(v, AnswerOffer)}
    assert ("o_steam", str(w6.STEAM[name])) in given, name
    assert all(u in p.save.unlocked for u in PAIR), f"{name}: the pair joined"
    offer, answer = w6.trench(name)
    if (str(offer), str(answer)) in given:
        assert completions(p.save, p.rules, w6.TRENCH) == (0 if str(answer).endswith("_no") else 1), name


@pytest.mark.parametrize("thirtyeight_route", ["typical"], indirect=True)
def test_nothing_past_b28_tells_another_moment(thirtyeight_route: Route):
    """Played on three days from B28's visit with nobody deciding, no trigger with a story line fires: the end card is the
    last thing written. The control, read from the route's own play with no second play-on: between B27's visit and B28's
    the same reading tells day thirty-eight's moments."""
    _, p = thirtyeight_route
    assert told_after(p.save, p) == set()
    assert {"t_x8", "t_x9"} <= told_between(v1.exit_save(p, verdicts.THIRTY_SEVEN), p.save, p)


def test_every_chip_shown_in_day_thirty_eight_has_a_cure(thirtyeight_cures: list[str]):
    assert thirtyeight_cures == []


def test_the_babysitter_ends_level_across_day_thirty_eight(two_am_thirtyeight_run: tuple[Measured, Measured]):
    assert compare(*two_am_thirtyeight_run) == []
