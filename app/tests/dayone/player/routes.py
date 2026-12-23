"""Day one's routes, each played once per pytest session (docs/engineering.md, "Fast from the start"): the opening as
its typical player plays it, then the route's visits (schedules.py) with its knobs (policy.Knobs). A push plays
PUSH_ROUTES at seed 0; the nightly deep run (HYPOTHESIS_PROFILE=ci) every route at seeds 0-2. No route's play runs
past one game day. Tests read a play through the fixtures in conftest.py, never play their own."""
from dataclasses import dataclass, field
from functools import cache

from tests.dayone.player.player import DayOnePlayer, route_player
from tests.dayone.player.policy import Knobs
from tests.dayone.player.schedules import schedule
from tests.rules.play.routes import DEEP

DAY_S = 24 * 3600


@dataclass(frozen=True)
class Route:
    schedule: str
    knobs: Knobs = field(default_factory=Knobs)
    reaction: tuple[int, int] = (2, 4)


ROUTES: dict[str, Route] = {
    "typical": Route("typical"),
    "sharp": Route("sharp", reaction=(1, 3)),
    "by_hand": Route("by_hand", Knobs(rising_rule=False, queue=False, hunger_rule=False, screen_rule=False)),
    "larder_first": Route("typical", Knobs(first_build="build_larder")),
    "evenings": Route("evenings"),
    "lunch": Route("lunch"),
    "whenever": Route("whenever"),
}
"""typical: evenings and a night's sleep; sharp: back every hour or two; by_hand: no rule, no queue; larder_first: the
other build first; evenings: a workday player's day (nothing 09:30-18:30); lunch: with a lunch-break visit; whenever:
random times, the queue and the rules."""
TOOL_USERS = frozenset({"typical", "sharp", "whenever", "evenings", "lunch", "larder_first"})
"""The players who use the queue and the rules the game teaches, held to the queueable check."""
REPORTED = frozenset({"by_hand"})
"""The routes that write no rules, never held to a floor (docs/decisions/simulator.md, "Length"): the story checks that
every other route meets are not asked of them. `keeper` is not a day-one route."""
PUSH_ROUTES = ("typical", "by_hand", "whenever")
SEEDS = (0, 1, 2) if DEEP else (0,)


def plays() -> list[tuple[str, int]]:
    return [(name, seed) for name in (ROUTES if DEEP else PUSH_ROUTES) for seed in SEEDS]


@cache
def day(name: str, seed: int = 0) -> DayOnePlayer:
    r = ROUTES[name]
    p = route_player(schedule(r.schedule, 0, seed), r.knobs, seed)
    p.reaction = r.reaction
    p.play_day(lambda end: schedule(r.schedule, end, seed))   # a clock schedule places visits by the end's time
    assert p.save.time <= DAY_S, f"{name}-{seed} played {p.save.time / 3600:.1f} game hours: a test plays no more than a day"
    return p
