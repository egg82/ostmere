"""`python -m ashfall_app.jobs reminders`, each minute: send the reminders and hands-free notices that are due
(reminders/run.py, reminders/notices.py), drain the writer's queued jobs (jobs/writer.py), then keep the catch-up of
saves whose players are away ahead of their clocks (saves/ahead.py) for what is left of AHEAD_RUN_S. All of it is the old
game's: once the new one is released (game/versions.py) a run does none of it."""

import logging
import os
import sys
import time
from collections.abc import Callable, Mapping
from datetime import datetime
from functools import cache

from sqlalchemy import Engine

from .. import clock, logs
from ..db import unit
from ..db.engine import open_database
from ..db.handsfree import Latest
from ..game.versions import RELEASED
from ..rules.schema import Opening, load_opening
from ..reminders.config import load_config, min_busy_s
from ..reminders.notices import run_notices
from ..reminders.run import run
from ..reminders.sender import WebPushSender
from ..reminders.story import Moment, run_story
from ..saves import ahead, handsfree
from ..saves import story as story_moments
from ..saves.interface import Ruleset
from ..saves.ruleset import build_release, ruleset
from ..saves.wall import wall_budget
from ..writer.live import build_writer
from . import writer

log = logging.getLogger("ashfall.reminders")


AHEAD_RUN_S = 40.0
"""Wall seconds a run spends on the writer's jobs and keeping saves ahead, after the reminders, so the next minute's run
starts on time."""


def main(env: Mapping[str, str] = os.environ) -> int:
    """0 when the run finished, the new game is released, or there are neither VAPID keys nor a database to run with; 2 when
    VAPID keys are set and DATABASE_URL is missing; a failed run raises, which the CronJob shows as a failed pod."""
    if RELEASED:
        logs.info(log, "reminders.skip", why="new_game_released")
        return 0
    cfg = load_config(env)
    if cfg is None:
        logs.info(log, "reminders.skip", why="no_vapid_config")
    url = env.get("DATABASE_URL", "")
    if not url:
        if cfg is None:
            return 0
        print("DATABASE_URL is not set", file=sys.stderr)
        return 2
    database = open_database(url)
    opening = cache(load_opening)
    rules = shipped(env.get("BUILD_VERSION", "dev"), opening)
    sender = None if cfg is None else WebPushSender(cfg)
    try:
        if sender is not None:
            run(database.engine, sender, clock.system)
            run_notices(database.engine, sender, clock.system, refresher(database.engine, rules))
        t0 = time.perf_counter()
        writer.drain(database.engine, build_writer(env), opening, lambda: clock.system().date())
        ahead.keep(database.engine, rules, clock.system, max(0.0, AHEAD_RUN_S - (time.perf_counter() - t0)))
        if sender is not None:
            run_story(database.engine, sender, clock.system, story_moment(database.engine, opening, rules))
    finally:
        database.close()
    return 0


def shipped(build: str, opening: Callable[[], Opening]) -> Callable[[], Ruleset]:
    """The rules this image ships, read when first asked for: most runs need none, and reading the content takes a
    while."""
    held: list[Ruleset] = []

    def rules() -> Ruleset:
        if not held:
            held.append(ruleset(opening(), build, build_release()))
        return held[0]
    return rules


def story_moment(engine: Engine, opening: Callable[[], Opening], rules: Callable[[], Ruleset]) -> Moment:
    """When a save's first unseen story moment landed (saves/story.py), under the rules this image ships."""
    triggers = cache(lambda: story_moments.moment_triggers(opening(), rules().rules))

    def moment(save_id: int, account_id: int) -> datetime | None:
        with unit.read(engine) as conn:
            return story_moments.first_moment(conn, save_id, account_id, rules(), triggers())
    return moment


def refresher(engine: Engine, rules: Callable[[], Ruleset]) -> Callable[[Latest], bool]:
    """The refresh of one save's hands-free answer, under the rules this image ships."""
    def refresh(latest: Latest) -> bool:
        return handsfree.refresh(engine, rules(), latest, min_busy_s(), wall_budget())
    return refresh
