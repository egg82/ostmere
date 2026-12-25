"""`python -m ashfall_app.jobs reminders`, each minute: send the absence reminders that are due (reminders/run.py), then do the
old game's part (jobs/old_game.py) until the new one is released (ashfall_app.RELEASED). The other two kinds are the old
game's: from then on a device with only those on is kept as it is and sent nothing."""

import logging
import os
import sys
from collections.abc import Mapping

from .. import RELEASED, clock, logs
from ..db.engine import open_database
from ..reminders.config import load_config
from ..reminders.run import run
from ..reminders.sender import WebPushSender

log = logging.getLogger("ashfall.reminders")


def main(env: Mapping[str, str] = os.environ) -> int:
    """0 when the run finished or there is nothing to run with (no VAPID keys, and no database or the new game released); 2 when
    VAPID keys are set and DATABASE_URL is missing; a failed run raises, which the CronJob shows as a failed pod."""
    cfg = load_config(env)
    if cfg is None:
        logs.info(log, "reminders.skip", why="no_vapid_config")
        if RELEASED:
            return 0
    url = env.get("DATABASE_URL", "")
    if not url:
        if cfg is None:
            return 0
        print("DATABASE_URL is not set", file=sys.stderr)
        return 2
    database = open_database(url)
    sender = None if cfg is None else WebPushSender(cfg)
    try:
        if sender is not None:
            run(database.engine, sender, clock.system, off=("hands_free", "story") if RELEASED else ())
        if not RELEASED:
            from . import old_game   # imported here: it loads the old game's rules, which a released run does without
            old_game.run(database.engine, sender, env)
    finally:
        database.close()
    return 0
