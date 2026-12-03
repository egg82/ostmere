"""Week two's routes: each week-one route (weekone/routes.py) played on from G2's visit through day eight to the visit B9
is seen in. The week-one play is copied, not replayed: up to G2 being seen both plays make the same moves, since day
eight's chapter starts at G2, so the copy re-enters G2's visit at the moment the week-one play left it and plays on with
day eight's moves (DayOnePlayer.play_on). The one difference from a play from the start: day eight's moves in G2's
visit wait until that moment (the week-one play leaves once nothing of its own is left to act on). Played once per
pytest session, in a fixture's setup (docs/engineering.md, "Fast from the start"). Day nine's play is day eight's copied
the same way at B9's visit and given day nine, day eleven's day nine's at B10's visit, and day twelve's day eleven's at B11's.
Day fifteen's is day twelve's copied at S4's visit and given day fifteen, the first of week three's, day sixteen's
day fifteen's copied at B14's, day eighteen's day sixteen's copied at B15's, day nineteen's day eighteen's copied
at B16's, day twenty-two's, week four's first, day nineteen's copied at T13's, and day twenty-three's day twenty-two's
copied at B19's, day twenty-five's day twenty-three's copied at B20's, day twenty-seven's day twenty-five's copied
at B21's, day twenty-nine's, week five's first, day twenty-seven's copied at I13's, day thirty's day
twenty-nine's copied at B22's, day thirty-one's day thirty's copied at B23's, day thirty-three's day
thirty-one's copied at B24's, day thirty-six's, week six's first, day thirty-three's copied at Y15's, day
thirty-seven's day thirty-six's copied at B26's, day thirty-eight's day thirty-seven's copied at B27's, day
thirty-nine's day thirty-eight's copied at B28's, day forty-three's, week seven's first, day thirty-nine's copied at
X15's, day forty-four's day forty-three's copied at B30's, day forty-five's day forty-four's copied at B31's, day
forty-six's day forty-five's copied at B32's, day fifty's, week eight's first, day forty-six's copied at W16's, day
fifty-one's day fifty's copied at B34's, day fifty-two's day fifty-one's copied at B35's, and day fifty-three's day
fifty-two's copied at B36's.
Each chapter plays on from the saved end of the one before (ends.py) where the route's is saved and the saves are present, so a session plays each
chapter once and week one not at all; where the chapter's own end is saved under today's key, the play is that end, read
and not played (`own_end`), and the chapter-saves link job that keeps it replays the chapter against it; `played` is the same
chain from the start, which the saved ends are written from."""
import copy
import gc
from functools import cache

from tests.daythree.play.chapter import Later
from tests.daytwo.play.player import DayTwoPlayer
from tests.weekone import content as w1
from tests.weekone.routes import week1
from tests.weektwo import content as w2
from tests.weektwo import ends, keys
from tests.weektwo import weekfive as w5
from tests.weektwo import weeksix as w6
from tests.weektwo import weekseven as w7
from tests.weektwo import weekfour as w4
from tests.weektwo import weekeight as w8

PUSH_ROUTES = ("typical", "sharp", "babysitter", "whenever")
NINE_PUSH_ROUTES = ("typical", "sharp", "whenever")
"""Day nine's plays on a push: the banded routes and the 2 AM test's (the babysitter's own play is the nightly run's)."""
ELEVEN_PUSH_ROUTES = NINE_PUSH_ROUTES
"""Day eleven's, the same."""
TWELVE_PUSH_ROUTES = NINE_PUSH_ROUTES
"""Day twelve's, the same."""
FIFTEEN_PUSH_ROUTES = NINE_PUSH_ROUTES
"""Day fifteen's, the same."""
SIXTEEN_PUSH_ROUTES = NINE_PUSH_ROUTES
"""Day sixteen's, the same."""
EIGHTEEN_PUSH_ROUTES = NINE_PUSH_ROUTES
"""Day eighteen's, the same."""
NINETEEN_PUSH_ROUTES = NINE_PUSH_ROUTES
"""Day nineteen's, the same."""
TWENTYTWO_PUSH_ROUTES = NINE_PUSH_ROUTES
"""Day twenty-two's, the same."""
TWENTYTHREE_PUSH_ROUTES = NINE_PUSH_ROUTES
"""Day twenty-three's, the same."""
TWENTYFIVE_PUSH_ROUTES = NINE_PUSH_ROUTES
"""Day twenty-five's, the same."""
TWENTYSEVEN_PUSH_ROUTES = NINE_PUSH_ROUTES
"""Day twenty-seven's, the same."""
TWENTYNINE_PUSH_ROUTES = NINE_PUSH_ROUTES
"""Day twenty-nine's, the same."""
THIRTY_PUSH_ROUTES = NINE_PUSH_ROUTES
"""Day thirty's, the same."""
THIRTY_ONE_PUSH_ROUTES = NINE_PUSH_ROUTES
"""Day thirty-one's, the same."""
THIRTY_THREE_PUSH_ROUTES = NINE_PUSH_ROUTES
"""Day thirty-three's, the same."""
THIRTY_SIX_PUSH_ROUTES = NINE_PUSH_ROUTES
"""Day thirty-six's, the same."""
THIRTY_SEVEN_PUSH_ROUTES = NINE_PUSH_ROUTES
"""Day thirty-seven's, the same."""
THIRTY_EIGHT_PUSH_ROUTES = NINE_PUSH_ROUTES
"""Day thirty-eight's, the same."""
THIRTY_NINE_PUSH_ROUTES = NINE_PUSH_ROUTES
"""Day thirty-nine's, the same."""
FORTY_THREE_PUSH_ROUTES = NINE_PUSH_ROUTES
"""Day forty-three's, the same."""
FORTY_FOUR_PUSH_ROUTES = NINE_PUSH_ROUTES
"""Day forty-four's, the same."""
FORTY_FIVE_PUSH_ROUTES = NINE_PUSH_ROUTES
"""Day forty-five's, the same."""
FORTY_SIX_PUSH_ROUTES = NINE_PUSH_ROUTES
"""Day forty-six's, the same."""
FIFTY_PUSH_ROUTES = NINE_PUSH_ROUTES
"""Day fifty's, the same."""
FIFTY_ONE_PUSH_ROUTES = NINE_PUSH_ROUTES
"""Day fifty-one's, the same."""
FIFTY_TWO_PUSH_ROUTES = NINE_PUSH_ROUTES
"""Day fifty-two's, the same."""
FIFTY_THREE_PUSH_ROUTES = NINE_PUSH_ROUTES
"""Day fifty-three's, the same."""
REPORT_ROUTES = ("typical", "sharp", "evenings", "whenever", "babysitter")


def play_on(p: DayTwoPlayer, laters: tuple[Later, ...], until: int | None = None, resume: bool = False) -> DayTwoPlayer:
    """A copy of `p` given `laters` and played on until the last one's stop beat's visit ends, or with `until` before the
    first visit starting at or after it; `resume` goes on from a play `until` stopped (DayOnePlayer.play_rest). `p` is
    untouched; the copy shares its rules object (the engine caches by its identity) and the saves, views and lines it has
    recorded, which are immutable values: copying them would cost most of the copy and change nothing."""
    kept = [p.rules, *p.lines, *p.decided, *(x for moment in p.history for x in moment)]
    q = copy.deepcopy(p, {id(x): x for x in kept})
    q.laters = laters
    # A play makes no reference cycles (the collector found none in whenever's fortythree or thirtynine), so its
    # passes over the play's young saves are all cost: about a tenth of a late chapter.
    collecting = gc.isenabled()
    gc.disable()
    try:
        if resume:
            q.play_rest(until)
        else:
            q.play_on(until)
    finally:
        if collecting:
            gc.enable()
    return q


CHAPTERS = keys.ORDER[1:]
"""Week two's chapters, week three's four, week four's four and week five's four and week six's four, in the order their plays build on
each other."""
BEFORE = {"eight": "week1", "nine": "eight", "eleven": "nine", "twelve": "eleven", "fifteen": "twelve",
          "sixteen": "fifteen", "eighteen": "sixteen", "nineteen": "eighteen", "twentytwo": "nineteen",
          "twentythree": "twentytwo", "twentyfive": "twentythree", "twentyseven": "twentyfive",
          "twentynine": "twentyseven", "thirty": "twentynine", "thirtyone": "thirty",
          "thirtythree": "thirtyone", "thirtysix": "thirtythree", "thirtyseven": "thirtysix",
          "thirtyeight": "thirtyseven", "thirtynine": "thirtyeight",
          "fortythree": "thirtynine", "fortyfour": "fortythree", "fortyfive": "fortyfour",
          "fortysix": "fortyfive", "fifty": "fortysix", "fiftyone": "fifty", "fiftytwo": "fiftyone",
          "fiftythree": "fiftytwo"}
SAVED: dict[str, tuple[str, ...]] = {"week1": PUSH_ROUTES, "eight": NINE_PUSH_ROUTES, "nine": ELEVEN_PUSH_ROUTES, "eleven": TWELVE_PUSH_ROUTES,
         "twelve": FIFTEEN_PUSH_ROUTES, "fifteen": SIXTEEN_PUSH_ROUTES, "sixteen": EIGHTEEN_PUSH_ROUTES,
         "eighteen": NINETEEN_PUSH_ROUTES, "nineteen": TWENTYTWO_PUSH_ROUTES,
         "twentytwo": TWENTYTHREE_PUSH_ROUTES, "twentythree": TWENTYFIVE_PUSH_ROUTES,
         "twentyfive": TWENTYSEVEN_PUSH_ROUTES, "twentyseven": TWENTYNINE_PUSH_ROUTES,
         "twentynine": THIRTY_PUSH_ROUTES, "thirty": THIRTY_ONE_PUSH_ROUTES,
         "thirtyone": THIRTY_THREE_PUSH_ROUTES, "thirtythree": THIRTY_SIX_PUSH_ROUTES,
         "thirtysix": THIRTY_SEVEN_PUSH_ROUTES, "thirtyseven": THIRTY_EIGHT_PUSH_ROUTES,
         "thirtyeight": THIRTY_NINE_PUSH_ROUTES, "thirtynine": FORTY_THREE_PUSH_ROUTES,
         "fortythree": FORTY_FOUR_PUSH_ROUTES, "fortyfour": FORTY_FIVE_PUSH_ROUTES,
         "fortyfive": FORTY_SIX_PUSH_ROUTES, "fortysix": FIFTY_PUSH_ROUTES,
         "fifty": FIFTY_ONE_PUSH_ROUTES, "fiftyone": FIFTY_TWO_PUSH_ROUTES,
         "fiftytwo": FIFTY_THREE_PUSH_ROUTES}
"""The routes whose end of each chapter is saved (ends.py): the ones the next chapter plays on a push, seed 0."""


def unread(order: tuple[str, ...], before: dict[str, str], saved: dict[str, tuple[str, ...]]) -> dict[str, tuple[str, ...]]:
    """The chapters of `order` no later chapter plays on from (so `saved` has none), each with the push routes of the chapter
    before it: their ends are saved too, for the design to read."""
    return {c: saved[before[c]] for c in order[1:] if c not in saved}


UNREAD = unread(keys.ORDER, BEFORE, SAVED)
DAYS = {"eight": w2.day_eight, "nine": w2.day_nine, "eleven": w2.day_eleven, "twelve": w2.day_twelve,
        "fifteen": w2.day_fifteen, "sixteen": w2.day_sixteen, "eighteen": w2.day_eighteen,
        "nineteen": w2.day_nineteen, "twentytwo": w4.day_twenty_two,
        "twentythree": w4.day_twenty_three, "twentyfive": w4.day_twenty_five, "twentyseven": w4.day_twenty_seven,
        "twentynine": w5.day_twenty_nine, "thirty": w5.day_thirty,
        "thirtyone": w5.day_thirty_one, "thirtythree": w5.day_thirty_three,
        "thirtysix": w6.day_thirty_six, "thirtyseven": w6.day_thirty_seven,
        "thirtyeight": w6.day_thirty_eight, "thirtynine": w6.day_thirty_nine,
        "fortythree": w7.day_forty_three, "fortyfour": w7.day_forty_four,
        "fortyfive": w7.day_forty_five, "fortysix": w7.day_forty_six, "fifty": w8.day_fifty,
        "fiftyone": w8.day_fifty_one, "fiftytwo": w8.day_fifty_two,
        "fiftythree": w8.day_fifty_three}


def laters(chapter: str, name: str) -> tuple[Later, ...]:
    """The chapters a play through `chapter` ("week1" or one of CHAPTERS) is given: week one's, then week two's to it."""
    own = CHAPTERS[:CHAPTERS.index(chapter) + 1] if chapter in CHAPTERS else ()
    return (*w1.chapters(), *(DAYS[c](name) for c in own))


hidden_play_in: str | None = None
"""The id of the test whose body is running, set by tests/weektwo/conftest.py; None outside one, and for a test that names
its shard. A play built then is one the shard routing (`play_of`) cannot see."""


def refuse_hidden_play(chapter: str, name: str) -> None:
    if hidden_play_in is not None:
        raise AssertionError(f"{hidden_play_in} builds the play of {chapter} on {name} in its body; take the route's "
                             f"fixture (tests/weektwo/conftest.py) so play_of places it in that chapter's shard")


@cache
def played(chapter: str, name: str, seed: int = 0) -> DayTwoPlayer:
    """A play through `chapter` from the start, reading no saved end: what tools/chapter_saves.py saves."""
    refuse_hidden_play(chapter, name)
    if chapter == "week1":
        return week1(name, seed)
    return play_on(played(BEFORE[chapter], name, seed), laters(chapter, name))


@cache
def saved_end(chapter: str, name: str) -> DayTwoPlayer:
    """The saved play through `chapter` on route `name`, seed 0 (ends.py); where none is saved, that play from the
    start."""
    return ends.load(chapter, name, laters(chapter, name)) if ends.available(chapter) else played(chapter, name)


def start(chapter: str, name: str, seed: int) -> DayTwoPlayer:
    """The play `chapter` plays on from: the saved end of the chapter before when the route's is saved, else that
    chapter played on from its own start (week one from the start)."""
    before = BEFORE[chapter]
    if seed == 0 and name in SAVED[before]:
        return saved_end(before, name)
    return week1(name, seed) if before == "week1" else from_saved(before, name, seed)


@cache
def replayed(chapter: str, name: str, seed: int = 0) -> DayTwoPlayer:
    """`chapter` played on from `start`, as the link job that writes or rechecks its saved end plays it."""
    refuse_hidden_play(chapter, name)
    return play_on(start(chapter, name, seed), laters(chapter, name))


def own_end(chapter: str, name: str, seed: int) -> bool:
    """Whether the play through `chapter` is its own saved end: seed 0, a route saved there (SAVED, or UNREAD for the
    newest chapter), saved under today's key (not a base's, ends.BASE_KEYS). The job that keeps such an end, a link or
    the unread part, plays the chapter again and fails if they differ (tools/chapter_saves.py `recheck`); one it writes
    is the play."""
    return seed == 0 and name in (*SAVED.get(chapter, ()), *UNREAD.get(chapter, ())) \
        and ends.key(chapter) == keys.key(chapter) \
        and ends.manifest(chapter).exists() and ends.player_path(chapter, name).exists()


@cache
def from_saved(chapter: str, name: str, seed: int = 0) -> DayTwoPlayer:
    """The play through `chapter`: its own saved end where `own_end`, else `replayed`."""
    refuse_hidden_play(chapter, name)
    own = own_end(chapter, name, seed)
    print(f"event=weektwo.play chapter={chapter} route={name} seed={seed} from={'saved' if own else 'played'}", flush=True)
    return saved_end(chapter, name) if own else replayed(chapter, name, seed)


def week_one(name: str) -> DayTwoPlayer:
    """Week one's play on a saved route, read from its saved end (week one's job holds it to the play)."""
    return saved_end("week1", name)


def week2(name: str, seed: int = 0) -> DayTwoPlayer:
    """A play to G2's visit played on through day eight to B9's visit."""
    return from_saved("eight", name, seed)


def nine(name: str, seed: int = 0) -> DayTwoPlayer:
    """Day eight's play played on through day nine to B10's visit."""
    return from_saved("nine", name, seed)


def eleven(name: str, seed: int = 0) -> DayTwoPlayer:
    """Day nine's play played on through day eleven to B11's visit."""
    return from_saved("eleven", name, seed)


def twelve(name: str, seed: int = 0) -> DayTwoPlayer:
    """Day eleven's play played on through day twelve to S4's visit, week two's last."""
    return from_saved("twelve", name, seed)


def fifteen(name: str, seed: int = 0) -> DayTwoPlayer:
    """Day twelve's play played on through day fifteen to B14's visit."""
    return from_saved("fifteen", name, seed)


def sixteen(name: str, seed: int = 0) -> DayTwoPlayer:
    """Day fifteen's play played on through day sixteen to B15's visit."""
    return from_saved("sixteen", name, seed)


def eighteen(name: str, seed: int = 0) -> DayTwoPlayer:
    """Day sixteen's play played on through day eighteen to B16's visit."""
    return from_saved("eighteen", name, seed)


def nineteen(name: str, seed: int = 0) -> DayTwoPlayer:
    """Day eighteen's play played on through day nineteen to T13's visit, the end of week three."""
    return from_saved("nineteen", name, seed)


def twentytwo(name: str, seed: int = 0) -> DayTwoPlayer:
    """Day nineteen's play played on through day twenty-two to B19's visit."""
    return from_saved("twentytwo", name, seed)


def twentythree(name: str, seed: int = 0) -> DayTwoPlayer:
    """Day twenty-two's play played on through day twenty-three to B20's visit."""
    return from_saved("twentythree", name, seed)


def twentyfive(name: str, seed: int = 0) -> DayTwoPlayer:
    """Day twenty-three's play played on through day twenty-five to B21's visit."""
    return from_saved("twentyfive", name, seed)


def twentyseven(name: str, seed: int = 0) -> DayTwoPlayer:
    """Day twenty-five's play played on through day twenty-seven to I13's visit."""
    return from_saved("twentyseven", name, seed)


def twentynine(name: str, seed: int = 0) -> DayTwoPlayer:
    """Day twenty-seven's play played on through day twenty-nine to B22's visit."""
    return from_saved("twentynine", name, seed)


def thirty(name: str, seed: int = 0) -> DayTwoPlayer:
    """Day twenty-nine's play played on through day thirty to B23's visit."""
    return from_saved("thirty", name, seed)


def thirtyone(name: str, seed: int = 0) -> DayTwoPlayer:
    """Day thirty's play played on through day thirty-one to B24's visit."""
    return from_saved("thirtyone", name, seed)


def thirtythree(name: str, seed: int = 0) -> DayTwoPlayer:
    """Day thirty-one's play played on through day thirty-three to Y15's visit, night 35."""
    return from_saved("thirtythree", name, seed)


def thirtysix(name: str, seed: int = 0) -> DayTwoPlayer:
    """Day thirty-three's play played on through day thirty-six to B26's visit."""
    return from_saved("thirtysix", name, seed)


def thirtyseven(name: str, seed: int = 0) -> DayTwoPlayer:
    """Day thirty-six's play played on through day thirty-seven to B27's visit."""
    return from_saved("thirtyseven", name, seed)


def thirtyeight(name: str, seed: int = 0) -> DayTwoPlayer:
    """Day thirty-seven's play played on through day thirty-eight to B28's visit."""
    return from_saved("thirtyeight", name, seed)


def thirtynine(name: str, seed: int = 0) -> DayTwoPlayer:
    """Day thirty-eight's play played on through day thirty-nine and night 42 to X15's visit."""
    return from_saved("thirtynine", name, seed)


def fortythree(name: str, seed: int = 0) -> DayTwoPlayer:
    """Day thirty-nine's play played on through day forty-three to B30's visit."""
    return from_saved("fortythree", name, seed)


def fortyfour(name: str, seed: int = 0) -> DayTwoPlayer:
    """Day forty-three's play played on through day forty-four to B31's visit."""
    return from_saved("fortyfour", name, seed)


def fortyfive(name: str, seed: int = 0) -> DayTwoPlayer:
    """Day forty-four's play played on through day forty-five to B32's visit."""
    return from_saved("fortyfive", name, seed)


def fortysix(name: str, seed: int = 0) -> DayTwoPlayer:
    """Day forty-five's play played on through day forty-six to W16's visit."""
    return from_saved("fortysix", name, seed)


def fifty(name: str, seed: int = 0) -> DayTwoPlayer:
    """Day forty-six's play played on through day fifty to B34's visit."""
    return from_saved("fifty", name, seed)


def fiftyone(name: str, seed: int = 0) -> DayTwoPlayer:
    """Day fifty's play played on through day fifty-one to B35's visit."""
    return from_saved("fiftyone", name, seed)


def fiftytwo(name: str, seed: int = 0) -> DayTwoPlayer:
    """Day fifty-one's play played on through day fifty-two to B36's visit."""
    return from_saved("fiftytwo", name, seed)


def fiftythree(name: str, seed: int = 0) -> DayTwoPlayer:
    """Day fifty-two's play played on through day fifty-three to V16's visit, dusk 56, the edge of written content."""
    return from_saved("fiftythree", name, seed)
