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
from functools import cache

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
from tests.weektwo import counters, ends
from tests.weektwo import weekfive as w5
from tests.weektwo import weekfour as w4
from tests.weektwo import weeksix as w6
from tests.weektwo import weekseven as w7
from tests.weektwo import weekeight as w8
from tests.weektwo.routes import eighteen, eleven, fifteen, nine, nineteen, sixteen, thirty, thirtyone, thirtyeight, thirtynine, fortythree, fortyfour, fortyfive, fortysix, fifty, fiftyone, fiftytwo, fiftythree, thirtyseven, thirtysix, thirtythree, twelve, twentyfive, twentynine, twentyseven, twentythree, twentytwo, week2

EIGHT = w2.day_eight("typical")
"""The chapter's span: its start and stop beats are the same on every route."""
NINE = w2.day_nine("typical")
ELEVEN = w2.day_eleven("typical")
TWELVE = w2.day_twelve("typical")
FIFTEEN = w2.day_fifteen("typical")
SIXTEEN = w2.day_sixteen("typical")
EIGHTEEN = w2.day_eighteen("typical")
NINETEEN = w2.day_nineteen("typical")
TWENTYTWO = w4.day_twenty_two("typical")
TWENTYTHREE = w4.day_twenty_three("typical")
TWENTYFIVE = w4.day_twenty_five("typical")
TWENTYSEVEN = w4.day_twenty_seven("typical")
TWENTYNINE = w5.day_twenty_nine("typical")
THIRTY = w5.day_thirty("typical")
THIRTY_ONE = w5.day_thirty_one("typical")
THIRTY_THREE = w5.day_thirty_three("typical")
THIRTY_SIX = w6.day_thirty_six("typical")
THIRTY_SEVEN = w6.day_thirty_seven("typical")
THIRTY_EIGHT = w6.day_thirty_eight("typical")
THIRTY_NINE = w6.day_thirty_nine("typical")
FORTY_THREE = w7.day_forty_three("typical")
FORTY_FOUR = w7.day_forty_four("typical")
FORTY_FIVE = w7.day_forty_five("typical")
FORTY_SIX = w7.day_forty_six("typical")
FIFTY = w8.day_fifty("typical")
FIFTY_ONE = w8.day_fifty_one("typical")
FIFTY_TWO = w8.day_fifty_two("typical")
FIFTY_THREE = w8.day_fifty_three("typical")
BEATS = {EIGHT.start: ("B8", "B9"), NINE.start: ("B10",), ELEVEN.start: ("B11",), TWELVE.start: ("B12",),
         FIFTEEN.start: ("B14",), SIXTEEN.start: ("B15",), EIGHTEEN.start: ("B16",),
         NINETEEN.start: ("B17",), TWENTYTWO.start: ("B18", "B19"),
         TWENTYTHREE.start: ("B20",), TWENTYFIVE.start: ("B21",), TWENTYSEVEN.start: (),
         TWENTYNINE.start: ("B22",), THIRTY.start: ("B23",), THIRTY_ONE.start: ("B24",),
         THIRTY_THREE.start: ("B25",), THIRTY_SIX.start: ("B26",),
         THIRTY_SEVEN.start: ("B27",), THIRTY_EIGHT.start: ("B28",),
         THIRTY_NINE.start: ("B29",), FORTY_THREE.start: ("B30",), FORTY_FOUR.start: ("B31",),
         FORTY_FIVE.start: ("B32",), FORTY_SIX.start: ("B33",), FIFTY.start: ("B34",), FIFTY_ONE.start: ("B35",),
         FIFTY_TWO.start: ("B36",), FIFTY_THREE.start: ("B37",)}
"""The spine beats each chapter lands, by the beat it starts at, each held to its band."""
BOOSTS = (*v1.BOOSTS, str(w2.HIDE_FLAPS))
"""What the babysitter taps the second it can: week one's and the chapter's comfort. The build is its order's in both."""
AFTER_END_S = 3600


def days(p: DayTwoPlayer, chapter: Later = EIGHT) -> dict[str, float]:
    """The chapter's spine beats the route reached, in days from the save's start."""
    found = abs_band.reached(p.landed_at, p.history[0][0].time, abs_band.load_pace())
    return {b: d for b, d in found.items() if b in BEATS[chapter.start]}


CHAPTERS = {"eight": EIGHT, "nine": NINE, "eleven": ELEVEN, "twelve": TWELVE, "fifteen": FIFTEEN, "sixteen": SIXTEEN,
            "eighteen": EIGHTEEN, "nineteen": NINETEEN, "twentytwo": TWENTYTWO,
            "twentythree": TWENTYTHREE, "twentyfive": TWENTYFIVE, "twentyseven": TWENTYSEVEN,
            "twentynine": TWENTYNINE, "thirty": THIRTY, "thirtyone": THIRTY_ONE,
            "thirtythree": THIRTY_THREE, "thirtysix": THIRTY_SIX, "thirtyseven": THIRTY_SEVEN,
            "thirtyeight": THIRTY_EIGHT, "thirtynine": THIRTY_NINE, "fortythree": FORTY_THREE,
            "fortyfour": FORTY_FOUR, "fortyfive": FORTY_FIVE, "fortysix": FORTY_SIX, "fifty": FIFTY,
            "fiftyone": FIFTY_ONE, "fiftytwo": FIFTY_TWO, "fiftythree": FIFTY_THREE}
PLAYS = {"eight": week2, "nine": nine, "eleven": eleven, "twelve": twelve, "fifteen": fifteen, "sixteen": sixteen,
         "eighteen": eighteen, "nineteen": nineteen, "twentytwo": twentytwo,
         "twentythree": twentythree, "twentyfive": twentyfive, "twentyseven": twentyseven,
         "twentynine": twentynine, "thirty": thirty, "thirtyone": thirtyone,
         "thirtythree": thirtythree, "thirtysix": thirtysix, "thirtyseven": thirtyseven,
         "thirtyeight": thirtyeight, "thirtynine": thirtynine, "fortythree": fortythree,
         "fortyfour": fortyfour, "fortyfive": fortyfive, "fortysix": fortysix, "fifty": fifty,
         "fiftyone": fiftyone, "fiftytwo": fiftytwo, "fiftythree": fiftythree}
"""Each chapter's typical play is the one its counting reads."""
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


def exit_save(p: DayTwoPlayer, chapter: Later = EIGHT) -> Save:
    return v1.exit_save(p, chapter)


TWO_AM_PARTS = {"fiftytwo": 4, "fiftythree": 8}
"""The chapters whose 2 AM replay is played in parts, each paid by a setup of its own (tests/weektwo/conftest.py
`two_am_part`): their whole replay is past one test's timeout. A chapter not named plays it whole. The parts split the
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


@cache
def two_am_part(chapter: str, k: int, seed: int = 0) -> tuple[Measured, Measured]:
    """`two_am`'s replay pair stopped at the end of part `k` of the chapter's TWO_AM_PARTS, gone on from part k - 1's
    (parity.replay: a stop changes nothing), so the last part is the replay whole."""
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
