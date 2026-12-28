"""A save from before there was one rule for jobs with one place keeps the rule for every job and drops a job's own (EN44)."""
from typing import Any

from ashfall_app.game.versions import defaulted


def read(orders: dict[str, Any]) -> Any:
    """The document as the save reads it, untyped."""
    return defaulted({"economy": {"orders": orders}})


def test_the_rule_for_every_job_stays_and_a_jobs_own_goes() -> None:
    every = {"who": "rested", "card": None, "twice": True, "me": "any"}
    own = {"who": "best", "card": "walk", "twice": False, "me": "never"}
    kept = {"who": "rested", "twice": True, "me": "any"}
    for rows, party in ([every, own], kept), ([own, every], kept), ([own], None), ([], None):
        once = read({"parties": rows, "bill": ["salt"]})
        orders = once["economy"]["orders"]
        assert orders["party"] == party and orders["bill"] == ["salt"] and "parties" not in orders
        assert defaulted(once) == once
