"""A stopped clock names a store only when that store is dry (api/goals/goals.py; contract/goals/goals.txt, "Goals"):
the wait line reads "paused, out of {store}" off a stopped clock's first feed, so a clock stopped because nothing moves
its store (held, on a store) carries no feed that still holds some, and reads "not running" instead. Shape from a live
save: a held on-store clock whose feeds all hold some."""
from ashfall_app import engine as e
from ashfall_app.api.goals import goal_models as g
from ashfall_app.api.goals.goals import goals
from ashfall_app.rules.goals import GoalDef
from tests.engine.modifiers.held_impl_world import DRY, F, STASH, X, Q, world


def served(*fed_by: e.StoreId) -> g.Goal:
    wait = e.TriggerDef(e.TriggerId("wait"), e.AtLeast(e.StoreValue(X), 3 * Q, 3 * Q),
                        e.Outcome(unlocks=(e.Unlock(e.UnlockKind.CHIP, "b"),)))
    r = world(wait)
    s = e.new_save(r)
    defs = {"wait": GoalDef("clock", None, 0, fed_by=fed_by, on_store=True)}
    (clock,) = goals(s, r, e.view(s, r), defs)
    assert (clock.kind, clock.at, clock.stopped) == (g.GoalKind.CLOCK, None, True)
    return clock


def test_a_clock_stopped_with_its_feeds_holding_some_names_no_store() -> None:
    assert served(STASH, F).feeds == []


def test_a_clock_stopped_on_a_dry_feed_names_it() -> None:
    assert served(STASH, DRY).feeds == [str(DRY)]
