"""What stops a clock, and what the wait line names for it (api/goals/goals.py; contract/goals/goals.txt, "Goals").
A clock on a store is stopped only while a standing action that moves that store is unlocked and the store is not
moving: the player can start that. With every such action still locked it waits on the story, not on the player, so
it is no stopped clock. A stopped clock names a store only when that store is dry: the wait line reads "paused, out
of {store}" off its first feed. Shape from a live save: held clocks on stores whose only movers were still locked."""
from dataclasses import replace

from ashfall_app import engine as e
from ashfall_app.api.goals import goal_models as g
from ashfall_app.api.goals.goals import goals
from ashfall_app.rules.goals import GoalDef
from tests.engine.modifiers.held_impl_world import DRY, F, STASH, X, Q, world

MOVER = e.ActionId("mover")


def served(*fed_by: e.StoreId, locked: bool = False) -> list[g.Goal]:
    """A held clock on x, whose one mover makes x but is paused on the dry store."""
    wait = e.TriggerDef(e.TriggerId("wait"), e.AtLeast(e.StoreValue(X), 3 * Q, 3 * Q),
                        e.Outcome(unlocks=(e.Unlock(e.UnlockKind.CHIP, "b"),)))
    mover = e.StandingDef(MOVER, makes=(e.Flow(X, e.per_hour(1)),), costs=(e.Flow(DRY, e.per_hour(1)),))
    r = replace(world(wait), standing=(mover,), opening=() if locked else None)
    s = e.new_save(r)
    defs = {"wait": GoalDef("clock", None, 0, fed_by=fed_by, on_store=True, movers=(str(MOVER),))}
    return goals(s, r, e.view(s, r), defs)


def stopped_clock(*fed_by: e.StoreId) -> g.Goal:
    (clock,) = served(*fed_by)
    assert (clock.kind, clock.at, clock.stopped) == (g.GoalKind.CLOCK, None, True)
    return clock


def test_a_clock_whose_movers_are_all_locked_is_not_stopped() -> None:
    assert served(DRY, locked=True) == []


def test_a_clock_stopped_with_its_feeds_holding_some_names_no_store() -> None:
    assert stopped_clock(STASH, F).feeds == []


def test_a_clock_stopped_on_a_dry_feed_names_it() -> None:
    assert stopped_clock(STASH, DRY).feeds == [str(DRY)]
