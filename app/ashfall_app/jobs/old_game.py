"""The old game's part of the reminders job (jobs/reminders.py), each minute until the new one is released: the hands-free
notices that are due (reminders/notices.py), the writer's queued jobs (jobs/writer.py), then the catch-up of saves whose
players are away kept ahead of their clocks (saves/ahead.py) for what is left of AHEAD_RUN_S, and the story notices found in
it (reminders/story.py)."""

import time
from collections.abc import Callable, Mapping
from datetime import datetime
from functools import cache

from sqlalchemy import Engine

from .. import clock
from ..db import unit
from ..db.handsfree import Latest
from ..rules.schema import Opening, load_opening
from ..reminders.config import min_busy_s
from ..reminders.notices import run_notices
from ..reminders.sender import Sender
from ..reminders.story import Moment, run_story
from ..saves import ahead, handsfree
from ..saves import story as story_moments
from ..saves.interface import Ruleset
from ..saves.ruleset import build_release, ruleset
from ..saves.wall import wall_budget
from ..writer.live import build_writer
from . import writer

AHEAD_RUN_S = 40.0
"""Wall seconds a run spends on the writer's jobs and keeping saves ahead, after the reminders, so the next minute's run
starts on time."""


def run(engine: Engine, sender: Sender | None, env: Mapping[str, str]) -> None:
    """`sender` None: no VAPID keys, so no notice is looked for."""
    opening = cache(load_opening)
    rules = shipped(env.get("BUILD_VERSION", "dev"), opening)
    if sender is not None:
        run_notices(engine, sender, clock.system, refresher(engine, rules))
    t0 = time.perf_counter()
    writer.drain(engine, build_writer(env), opening, lambda: clock.system().date())
    ahead.keep(engine, rules, clock.system, max(0.0, AHEAD_RUN_S - (time.perf_counter() - t0)))
    if sender is not None:
        run_story(engine, sender, clock.system, story_moment(engine, opening, rules))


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
