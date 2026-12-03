"""Week two's checks on a played route through a chapter (docs/design/weeks/week-two-plan.md, item 1): what each gathered
store loses to its cap away from the chapter's end, and the 2 AM test from the visit before the chapter's to an hour
past its last beat; and what the readouts print (report.py): the chapter's spine beats beside their target days
(daytwo/readouts/abs_band.py), spend and decide on every visit with queuing a stage refused (counters.py), what each absence
between its visits opens, and each calendar day's arrivals; the same for days nine to twelve and for day fifteen,
week three's first, which plays on from day twelve's end. Each takes day eight unless given another chapter. Ids
and numbers only (CLAUDE.md, "Never spoil the owner")."""
import os
from math import isqrt
from collections import Counter
from collections.abc import Callable
from functools import cache, partial

from ashfall_app.engine import Save, SetQueue, TapCard, Verb
from tests.daythree.play import content as c3
from tests.daythree.counters import counters as dc
from tests.daythree.counters import visits
from tests.daythree.play.chapter import Later
from tests.daytwo.readouts import abs_band
from tests.daytwo.checks.checks import returns
from tests.daytwo.play.player import DayTwoPlayer
from tests.dayone.checks import checks
from tests.dayone.absence import daily
from tests.dayone.pacing.parity import Measured, Present, replay_pair
from tests.weekone import verdicts as v1
from tests.weektwo import content as w2
from tests.weektwo import counters, ends, keys, routes
from tests.weektwo.checks import chapter_checks

CHAPTERS: dict[str, Later] = {c: routes.DAYS[c]("typical") for c in routes.CHAPTERS}
"""Each chapter's span: its start and stop beats are the same on every route."""
PLAYS: dict[str, Callable[..., DayTwoPlayer]] = {c: partial(routes.from_saved, c) for c in routes.CHAPTERS}
"""Each chapter's play by route (and seed); the typical one is the one its counting reads."""
PUSH = {str(r["name"]): tuple(str(x) for x in r["push"]) for r in keys.ROWS[1:]}
"""The routes each chapter plays on a push (tests/weektwo/chapters.toml)."""
BEATS = {CHAPTERS[c].start: chapter_checks.lands(c) for c in CHAPTERS}
"""The spine beats each chapter lands, by the beat it starts at, each held to its band (checks/chapters.toml `lands`)."""
EIGHT, NINE, ELEVEN, TWELVE = (CHAPTERS[c] for c in ("eight", "nine", "eleven", "twelve"))
FIFTEEN, SIXTEEN, EIGHTEEN, NINETEEN = (CHAPTERS[c] for c in ("fifteen", "sixteen", "eighteen", "nineteen"))
TWENTYTWO, TWENTYTHREE, TWENTYFIVE, TWENTYSEVEN = (CHAPTERS[c] for c in ("twentytwo", "twentythree", "twentyfive", "twentyseven"))
TWENTYNINE, THIRTY, THIRTY_ONE, THIRTY_THREE = (CHAPTERS[c] for c in ("twentynine", "thirty", "thirtyone", "thirtythree"))
THIRTY_SIX, THIRTY_SEVEN, THIRTY_EIGHT, THIRTY_NINE = (CHAPTERS[c] for c in ("thirtysix", "thirtyseven", "thirtyeight", "thirtynine"))
FORTY_THREE, FORTY_FOUR = (CHAPTERS[c] for c in ("fortythree", "fortyfour"))
"""The chapters' spans by the names their tests were written with; a later chapter's tests read CHAPTERS."""
BOOSTS = (*v1.BOOSTS, str(w2.HIDE_FLAPS))
"""What the babysitter taps the second it can: week one's and the chapter's comfort. The build is its order's in both."""
AFTER_END_S = 3600


def days(p: DayTwoPlayer, chapter: Later = EIGHT) -> dict[str, float]:
    """The chapter's spine beats the route reached, in days from the save's start."""
    found = abs_band.reached(p.landed_at, p.history[0][0].time, abs_band.load_pace())
    return {b: d for b, d in found.items() if b in BEATS[chapter.start]}


PART_STEPS = 1
ALL = -1
"""The one part of a chapter whose readings are not saved: every heavy step, read by playing on (a run with no saved
ends; CI's runs that read the parts restore them)."""
Decided = dict[tuple[str, int], bool]


def parts(chapter: str) -> tuple[int, ...]:
    """The parts a chapter's counting is split into, each the next PART_STEPS heavy steps (counters.heavy) in order, so
    each part is its own test's setup and none passes the per-test timeout on a slow node: as many as its saved readings
    (ends.saved_readings) hold, read at collection from files the run already has, never by playing. With none saved, the one
    part ALL. A chapter with more heavy steps than its saved readings fails `decided_in`."""
    n = len(ends.saved_readings(chapter))
    return tuple(range(-(-n // PART_STEPS))) if n else (ALL,)


def chapter_visits(p: DayTwoPlayer, chapter: Later) -> list[dc.Visit]:
    first, last = v1.span(p, chapter)
    return visits.visits_of(p)[first - 1:last]


def heavy_steps(p: DayTwoPlayer, chapter: Later) -> list[tuple[str, int]]:
    """(visit label, step index) of each step whose reading runs the saves on."""
    return [(v.label, i) for v in chapter_visits(p, chapter) for i, s in enumerate(v.steps) if counters.heavy(s, p.rules)]


@cache
def decided_in(chapter: str, part: int) -> Decided:
    """Whether each of the part's heavy steps decides, kept once read: every step for ALL. Read from the saved readings
    (ends.saved_readings) where the saves are present; a step with none fails under ends.REQUIRE and is read here otherwise."""
    p, later = PLAYS[chapter]("typical"), CHAPTERS[chapter]
    heavy = heavy_steps(p, later)
    held = len(parts(chapter)) * PART_STEPS
    assert part == ALL or len(heavy) <= held, f"{chapter} has {len(heavy)} heavy steps, more than its {held} saved readings"
    mine = heavy if part == ALL else heavy[part * PART_STEPS:(part + 1) * PART_STEPS]
    saved = ends.saved_readings(chapter) if ends.available(chapter) else {}
    if os.environ.get(ends.REQUIRE):
        missing = [key for key in mine if key not in saved]
        assert not missing, f"{chapter}'s heavy steps {missing} have no saved reading: {ends.REWRITE}"
    return {key: saved[key] if key in saved else read(p, later, key) for key in mine}


def read(p: DayTwoPlayer, later: Later, key: tuple[str, int]) -> bool:
    """Whether the heavy step at `key` (visit label, step index) of `p`'s chapter `later` decides."""
    label, i = key
    steps = {v.label: v.steps for v in chapter_visits(p, later)}
    return counters.decides(steps[label][i], p.rules)


def typical_decided(chapter: str) -> Decided:
    """The typical route's heavy steps of a chapter, each read by its part."""
    found: Decided = {}
    for part in parts(chapter):
        found |= decided_in(chapter, part)
    return found


def counts(p: DayTwoPlayer, chapter: Later = EIGHT, decided: Decided | None = None) -> list[dc.Counts]:
    """The counters over the chapter's visits, taking the heavy steps' readings from `decided` when given (the typical
    route's, read in `decided_in`'s parts, so a test that follows them pays for the rest only)."""
    found: Decided = {} if decided is None else decided
    return [dc.Counts(v.label, v.gap, len(dc.spendable(v.returned, p.rules)),
                      sum(found[v.label, i] if (v.label, i) in found else counters.decides(s, p.rules)
                          for i, s in enumerate(v.steps))) for v in chapter_visits(p, chapter)]


def absences(p: DayTwoPlayer, chapter: Later) -> list[tuple[str, list[str]]]:
    """(label, what opened) for each absence between two of the chapter's visits, counted between the saves the play
    passed through (daytwo/checks/checks.py's reading), a trigger counting when its outcome tells a line."""
    first, last = v1.span(p, chapter)
    vs, back = p.visits[first - 1:last], returns(p)
    return [(f"V{a.index}->V{b.index}", checks.unlocks_between(p.rules, a.exit, back[b.start], told=True))
            for a, b in zip(vs, vs[1:]) if a.exit is not None and b.start in back]


WEEK_ONE_DAYS = 6
"""The whole calendar days week one's plays end inside (they end at about 6.93 days); week one's verdict holds those."""


DAY_PARTS = 4
"""How many parts a route's calendar days are counted in (`calendar_part`): a late chapter's whole count is past one
test's timeout, so a part is paid by a setup of its own (tests/weektwo/conftest.py `week_days_part`)."""
_parts: dict[tuple[int, int], tuple[DayTwoPlayer, list[Counter[str]]]] = {}
"""Each part counted, by the player's identity (the session's plays are cached, so one play is one object) and part."""


def calendar_part(p: DayTwoPlayer, k: int) -> list[Counter[str]]:
    """Part `k` of `calendar_days`, counted once per play: each day is counted from the play's saves at its two edges
    alone (daily.day_counts), so the parts are independent and together are the whole count. A later day costs more
    (a late save advances through more events), so part k ends at sqrt((k + 1) / DAY_PARTS) of the days: on day
    fifty-two's whenever play an even split left two thirds of the cost in the last part."""
    if (id(p), k) not in _parts:
        days = daily.whole_days(p, p.visits[-1].end) - WEEK_ONE_DAYS
        a, b = (WEEK_ONE_DAYS + isqrt(days * days * i // DAY_PARTS) for i in (k, k + 1))
        _parts[id(p), k] = p, daily.day_counts(p.rules, p.history, p.lines, p.history[0][0].time + a * daily.DAY_S, b - a,
                                               c3.opening3())
    return _parts[id(p), k][1]


def calendar_days(p: DayTwoPlayer) -> list[Counter[str]]:
    """The arrivals by kind of each whole calendar day after week one's the route was played through (dayone/daily.py)."""
    return [day for k in range(DAY_PARTS) for day in calendar_part(p, k)]


def chapter_days(chapter: str, name: str, p: DayTwoPlayer) -> list[Counter[str]]:
    """calendar_days of `p`, route `name`'s play through `chapter`, with the days settled at the saved end it played on
    from read from beside that end (ends.saved_days), not counted again: a chapter counts only the days its own play adds."""
    before = routes.BEFORE[chapter]
    have = ends.saved_days(before, name) if name in routes.SAVED[before] else []
    return counted_days(p, daily.whole_days(p, p.visits[-1].end), have)[WEEK_ONE_DAYS:]


def settled_days(p: DayTwoPlayer) -> int:
    """The whole days of `p`'s play no play on from it can change: those that close at or before its last save. A day is
    counted from the saves at its two edges and the lines inside it, and a play on only appends saves and lines after its
    start's last save, so such a day counts the same in the play on as here."""
    return (min(p.history[-1][0].time, p.save.time) - p.history[0][0].time) // daily.DAY_S


def counted_days(p: DayTwoPlayer, days: int, have: list[Counter[str]]) -> list[Counter[str]]:
    """`p`'s first `days` whole calendar days: `have` (counted on an earlier end of the same play) as they are, the rest
    counted from `p`'s saves and lines."""
    assert len(have) <= days, f"{len(have)} days carried into a play of {days}"
    first = p.history[0][0].time + len(have) * daily.DAY_S
    return [*have, *daily.day_counts(p.rules, p.history, p.lines, first, days - len(have), c3.opening3())]


def days_at_end(before: str | None, name: str, p: DayTwoPlayer) -> list[Counter[str]]:
    """The settled days of `p`, a play on from the end of `before`, that tools/chapter_saves.py saves beside `p`'s end
    (ends.days_path): the days written at `before` carried, the rest counted. The writer reads before's file before
    before's manifest is written, which comes at the end of its run."""
    return counted_days(p, settled_days(p), ends.read_days(before, name) if before else [])


def exit_save(p: DayTwoPlayer, chapter: Later = EIGHT) -> Save:
    return v1.exit_save(p, chapter)


TWO_AM_PARTS = {c: int(n) for c in CHAPTERS if (n := chapter_checks.row(c).get("two_am_parts"))}
"""The chapters whose 2 AM replay is played in parts (their row's `two_am_parts`, checks/chapters.toml), each paid by a
setup of its own (tests/weektwo/conftest.py `two_am_part`): their whole replay is past one test's timeout. A chapter not
named plays it whole. The parts split the
span evenly; its cost is not even (on day fifty-three's whenever play, locally, 348 s of about 1000 fell in a fifth of
it), so a chapter has parts enough that its dearest is well inside the timeout."""


def two_am(seed: int = 0, chapter: str = "eight") -> tuple[Measured, Measured]:
    """The whenever player's decisions from the visit before the chapter's first replayed as they were and as a
    babysitter given the same reveals, to an hour past its last beat; the build's order, the hunt's mix and the
    standing fights run in both. A presence step (Later.queued) the whenever player queued When ready, the babysitter,
    who keeps no queue, taps the second it is ready, as it does the comforts; one the whenever player tapped on its
    return it taps at that tap, as before. Any chapter's step counts: the replay opens in the chapter before, whose step
    can still be queued there."""
    return two_am_part(chapter, TWO_AM_PARTS.get(chapter, 1) - 1, seed)


_pairs: dict[tuple[str, int, int], tuple[Measured, Measured]] = {}
"""Each part's pair played, by (chapter, part, seed) however a caller spelled them: functools.cache keys `f(c, k)` and
`f(c, k, 0)` apart, and replayed every part before the one asked for a second time."""


def two_am_part(chapter: str, k: int, seed: int = 0) -> tuple[Measured, Measured]:
    """`two_am`'s replay pair stopped at the end of part `k` of the chapter's TWO_AM_PARTS, gone on from part k - 1's
    (parity.replay: a stop changes nothing), so the last part is the replay whole. Played once per part."""
    if (chapter, k, seed) not in _pairs:
        _pairs[chapter, k, seed] = _play_part(chapter, k, seed)
    return _pairs[chapter, k, seed]


def _play_part(chapter: str, k: int, seed: int) -> tuple[Measured, Measured]:
    play, later = PLAYS[chapter], CHAPTERS[chapter]
    w = play("whenever", seed)
    first = v1.span(w, later)[0]
    t = w.visits[first - 2].end
    i = next(i for i, (s, _) in enumerate(w.history) if s.time >= t)
    s0 = w.history[i][0]
    log: list[tuple[int, Verb]] = [(at, verb) for at, _, verb in w.decisions if at >= s0.time]
    present = Present.of(tuple((v.start, v.end) for v in w.visits), log)
    end = w.landed_at[w.stop_beat()] + AFTER_END_S
    queued = {e.verb.card for _, v in log if isinstance(v, SetQueue) for e in v.entries if isinstance(e.verb, TapCard)}
    steps = dict.fromkeys(c for ch in CHAPTERS.values() for c in ch.queued)
    boosts = (*BOOSTS, *(str(c) for c in steps if c in queued))
    parts = TWO_AM_PARTS.get(chapter, 1)
    until = end if k == parts - 1 else s0.time + (end - s0.time) * (k + 1) // parts
    return replay_pair(w.rules, s0, log, until, present, boosts, None if k == 0 else two_am_part(chapter, k - 1, seed))
