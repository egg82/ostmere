"""The wait line serves a stopped clock ahead of a farther running one (api/goals/goals.py; contract/goals/goals.txt,
"Goals"): the player can start the stopped wait and cannot shorten the running one."""
from dataclasses import replace

from ashfall_app import engine as e
from ashfall_app.api.goals import goal_models as g
from ashfall_app.api.goals.goals import goals
from ashfall_app.rules.goals import GoalDef
from tests.engine.modifiers.held_impl_world import DRY, Q, X, world

HOUR = 3600


def served(*, on_store: bool) -> list[g.Goal]:
    far = e.TriggerDef(e.TriggerId("far"), e.AfterTime(50 * HOUR), e.Outcome(unlocks=(e.Unlock(e.UnlockKind.CHIP, "a"),)))
    wait = e.TriggerDef(e.TriggerId("wait"), e.AtLeast(e.StoreValue(X), 3 * Q, 3 * Q),
                        e.Outcome(unlocks=(e.Unlock(e.UnlockKind.CHIP, "b"),)))
    mover = e.StandingDef(e.ActionId("mover"), makes=(e.Flow(X, e.per_hour(1)),), costs=(e.Flow(DRY, e.per_hour(1)),))
    r = replace(world(far, wait), standing=(mover,))
    s = e.new_save(r)
    defs = {"far": GoalDef("clock", None, 0), "wait": GoalDef("clock", None, 0, on_store=on_store, movers=("mover",))}
    return goals(s, r, e.view(s, r), defs)


def test_a_stopped_wait_wins_over_a_farther_running_clock() -> None:
    (clock,) = served(on_store=True)
    assert (clock.kind, clock.at, clock.stopped) == (g.GoalKind.CLOCK, None, True)


def test_a_wait_on_the_story_alone_does_not_stop_and_the_running_clock_shows() -> None:
    (clock,) = served(on_store=False)
    assert (clock.at, clock.stopped) == (50 * HOUR, False)
