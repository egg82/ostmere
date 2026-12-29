"""`python -m ashfall_app.jobs keep_ahead`, every ten minutes: play the towns that have fallen behind their clocks forward
(saves/towns/ahead.py), so that a player who comes back finds theirs caught up. It does that only with KEEP_AHEAD=on, which each
run reads: anything else turns the job off with no new image."""

import logging
import os
import sys
from collections.abc import Mapping

from .. import clock, logs
from ..db.engine import open_database

RUN_S = 420.0
"""Wall seconds of a run, which leaves the ten minutes room for its start and the step under way."""


log = logging.getLogger("ashfall.towns")


def main(env: Mapping[str, str] = os.environ) -> int:
    """0 when the run finished, towns that failed included (each is logged), or the job is off; 2 when DATABASE_URL is missing."""
    if env.get("KEEP_AHEAD") != "on":
        logs.info(log, "towns.ahead_off")
        return 0
    url = env.get("DATABASE_URL", "")
    if not url:
        print("DATABASE_URL is not set", file=sys.stderr)
        return 2
    from ..catalogue_file import CATALOGUE, EDGE, load_catalogue   # imported here: the other jobs do without the game
    from ..saves.towns import ahead
    database = open_database(url)
    try:
        ahead.keep(database.engine, load_catalogue(CATALOGUE, EDGE), clock.system, RUN_S)
    finally:
        database.close()
    return 0
