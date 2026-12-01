"""The pacing simulator's report and readouts for a played route through day eight (docs/design/weeks/week-two-plan.md, item
1): the hours day eight's beats land, its visits with spend and decide (queuing a stage refused) per visit and per
absence, the fights each runner fought and lost, the chapter's spine beats beside their target days, what each absence
opens, and what the stores lose to their caps away from the chapter's end; the same for days nine, eleven, twelve,
fifteen, sixteen, eighteen, nineteen, twenty-two, twenty-three and twenty-five; and the whole game's pacing readout (pacing.py).
The readouts (NAMES: per chapter, one per route and one for typical's visits) are committed under tests/readouts/ and
compared by test_weektwo_readouts.py; nothing in them is a threshold. Minutes, hours and ids only (CLAUDE.md, "Never
spoil the owner").

    python -m tests.weektwo.report typical sharp      # from app/: the named routes through day eight, seed 0
    python -m tests.weektwo.report typical --seeds 3  # seeds 0, 1 and 2
    python -m tests.weektwo.report typical --lines    # also each text key of day_eight.toml with its states
    python -m tests.weektwo.report typical --nine     # through day nine instead, with its absences' unlocks
    python -m tests.weektwo.report typical --eleven   # through day eleven, the same
    python -m tests.weektwo.report typical --twelve   # through day twelve to night 14, the same
    python -m tests.weektwo.report typical --fifteen  # through day fifteen to B14, the same
    python -m tests.weektwo.report typical --sixteen  # through day sixteen to B15, the same
    python -m tests.weektwo.report typical --eighteen  # through day eighteen to B16, the same
    python -m tests.weektwo.report typical --nineteen  # through day nineteen to T13, the same
    python -m tests.weektwo.report typical --twentytwo  # through day twenty-two to B19, the same
    python -m tests.weektwo.report typical --twentythree  # through day twenty-three to B20, the same
    python -m tests.weektwo.report typical --twentyfive  # through day twenty-five to B21, the same
    python -m tests.weektwo.report typical --twentyseven  # through day twenty-seven to I13, the same
    python -m tests.weektwo.report typical --twentynine  # through day twenty-nine to B22, the same
    python -m tests.weektwo.report typical --thirty  # through day thirty to B23, the same
    python -m tests.weektwo.report typical --thirtyone  # through day thirty-one to B24, the same
    python -m tests.weektwo.report typical --thirtythree  # through day thirty-three to Y15, the same
    python -m tests.weektwo.report typical --thirtysix  # through day thirty-six to B26, the same
    python -m tests.weektwo.report typical --thirtyseven  # through day thirty-seven to B27, the same
    python -m tests.weektwo.report typical --thirtyeight  # through day thirty-eight to B28, the same
    python -m tests.weektwo.report typical --thirtynine  # through day thirty-nine to X15, the same
    python -m tests.weektwo.report typical --fortythree  # through day forty-three to B30, the same
    python -m tests.weektwo.report typical --fortyfour  # through day forty-four to B31, the same
    python -m tests.weektwo.report typical --fortyfive  # through day forty-five to B32, the same
    python -m tests.weektwo.report typical --fortysix  # through day forty-six to W16, the same
    python -m tests.weektwo.report typical --fifty  # through day fifty to B34, the same
    python -m tests.weektwo.report typical --fiftyone  # through day fifty-one to B35, the same
    python -m tests.weektwo.report typical --fiftytwo  # through day fifty-two to B36, the same
    python -m tests.weektwo.report typical --fiftythree  # through day fifty-three to V16, the same
"""
import sys
import time

from collections import Counter

from ashfall_app.engine import StoreId, units
from ashfall_app.engine.loop.rates import store_value
from ashfall_app.rules.schema import DAY_EIGHT
from tests.daythree.play import content as c3
from tests.daythree.counters import counters
from tests.daythree.checks import lines
from tests.daythree.readouts.report import absence_line
from tests.daythree.play.chapter import Later
from tests.daytwo.readouts import abs_band
from tests.daytwo.checks import checks as checks2
from tests.daytwo.play.player import DayTwoPlayer
from tests.dayone.absence import daily
from tests.weekone import verdicts as v1
from tests.weekone.report import chapter_text, fought
from tests.weektwo import pacing, turn_figures, verdicts, weeksix_readout
from tests.weektwo.routes import (
    NINE_PUSH_ROUTES, eighteen, eleven, fifteen, nine, nineteen, sixteen, thirty, thirtyone, thirtyeight, thirtynine, fortythree, fortyfour, fortyfive, fortysix, fifty, fiftyone, fiftytwo, fiftythree, thirtyseven, thirtysix, thirtythree, twelve, twentyfive, twentynine, twentyseven, twentythree, twentytwo, week2,
)

HOURS = ("G2", "B8", "U1", "U2", "SL15", "SL16", "U3", "B9")
NINE_HOURS = ("B9", "E1", "SL18", "SL17", "E2", "E3", "B10")
ELEVEN_HOURS = ("B10", "O-family", "Z1", "O-guard", "Z2", "SL19", "Z3", "A31", "B11")
TWELVE_HOURS = ("B11", "S1", "SL20", "S2", "B12", "SL21", "S3", "N14", "A32", "S4")
FIFTEEN_HOURS = ("S4", "B13", "SL22", "T1", "SL23", "T3", "T2", "B14")
SIXTEEN_HOURS = ("B14", "O-road", "A36", "T4", "SL24", "SL25", "T5", "T6", "SL26", "A35", "B15")
EIGHTEEN_HOURS = ("B15", "SL27", "T7", "T8", "T9", "arr15", "B16")
NINETEEN_HOURS = ("B16", "T10", "T11", "SL28", "B17", "T12", "A38", "T13")
TWENTYTWO_HOURS = ("T13", "I1", "B18", "SL29", "I2", "I3", "I4", "SL30", "B19")
TWENTYTHREE_HOURS = ("B19", "SL31", "I5", "I6", "O-book", "SL32", "I7", "SL33", "A39", "B20")
TWENTYFIVE_HOURS = ("B20", "I8", "I9", "SL34", "SL35", "I10", "O-widowers", "B21")
TWENTYSEVEN_HOURS = ("B21", "I11", "SL36", "I12", "A40", "I13")
TWENTYNINE_HOURS = ("I13", "Y1", "SL37", "Y2", "Y3", "O-first-run", "A41", "B22")
THIRTY_HOURS = ("B22", "Y4", "SL38", "Y5", "Y6", "SL39", "Y7", "A42", "B23")
THIRTY_ONE_HOURS = ("B23", "Y8", "Y9", "O-burners", "SL40", "Y10", "SL41", "Y11", "A43", "B24")
THIRTY_THREE_HOURS = ("B24", "Y12", "Y13", "A44", "B25", "Y14", "Y15")
THIRTY_SIX_HOURS = ("Y15", "X1", "SL42", "X2", "X3", "A45", "B26")
THIRTY_SEVEN_HOURS = ("B26", "X4", "X6", "SL43", "X5", "X7", "B27")
THIRTY_EIGHT_HOURS = ("B27", "X8", "X9", "SL44", "O-steam", "X10", "A47", "B28")
THIRTY_NINE_HOURS = ("B28", "SL45", "X11", "X12", "SL46", "X13", "A48", "B29", "O-first-iron", "X14", "X15")
FORTY_THREE_HOURS = ("X15", "W1", "SL47", "W2", "W3", "A49", "B30")
FORTY_FOUR_HOURS = ("B30", "W5", "W4", "W6", "SL48", "O-hammer", "W7", "A50", "B31")
FORTY_FIVE_HOURS = ("B31", "W8", "W9", "SL49", "W10", "A51", "B32")
FORTY_SIX_HOURS = ("B32", "W11", "SL50", "W12", "W13", "W14", "A52", "B33", "O-fog", "W15", "W16")
FIFTY_HOURS = ("W16", "V1", "SL51", "V2", "V3", "A53", "B34")
FIFTY_ONE_HOURS = ("B34", "V4", "V5", "SL52", "V6", "V7", "A54", "B35")
FIFTY_TWO_HOURS = ("B35", "V8", "V9", "O-split", "V10", "V11", "SL53", "V12", "A55", "B36")
FIFTY_THREE_HOURS = ("B36", "V13", "SL54", "V14", "SB-face", "O-price", "A56", "B37", "V15", "V16")
ROUTES = NINE_PUSH_ROUTES
"""The routes each chapter's readout lists."""
PACING = tuple(f"weektwo-pacing-{r}" for r in ROUTES)
TURN_SEVEN = tuple(f"weektwo-turnseven-{r}" for r in ROUTES)
"""The figures week seven's design reads at its turn, from each route's play through night 42 (turn_figures.py)."""
"""The whole game's pacing readouts, one per route (pacing.py)."""
NAMES = (*(n for c in verdicts.CHAPTERS for n in (*(f"weektwo-{c}-{r}" for r in ROUTES), f"weektwo-{c}")), *PACING, *TURN_SEVEN)
BLOOM = StoreId("bloom")


def store_units(p: DayTwoPlayer, chapter: Later, store: StoreId) -> float:
    return store_value(verdicts.exit_save(p, chapter), store) / units(1)


def route_text(chapter: str, name: str, p: DayTwoPlayer, days: list[Counter[str]] | None) -> str:
    """A route's readout for one chapter: its spine beats beside their target days, what each absence between its
    visits opens, each calendar day's arrivals after week one's (`days`, from day nine on), week six's rows
    (weeksix_readout.py), and on typical's day twelve what the late store holds at the ends of days eleven and twelve."""
    later = verdicts.CHAPTERS[chapter]
    out = [abs_band.summary(name, verdicts.days(p, later), abs_band.load_pace())]
    out += [f"  away {label}: {len(opened)} {opened}" for label, opened in verdicts.absences(p, later)]
    if days is not None:
        out += [f"days after week one's {verdicts.WEEK_ONE_DAYS} with no arrival but lines: "
                f"{[verdicts.WEEK_ONE_DAYS + d for d in daily.empty_days(days)]}", *daily.lines_of(days)]
    if chapter in weeksix_readout.CHAPTERS:
        names = list(verdicts.CHAPTERS)
        out += weeksix_readout.rows(name, p, verdicts.CHAPTERS[names[names.index(chapter) - 1]], later)
    if chapter == "twelve" and name == "typical":
        out.append(f"{BLOOM} at the end of day eleven {store_units(p, verdicts.ELEVEN, BLOOM):.1f}, "
                   f"of day twelve {store_units(p, verdicts.TWELVE, BLOOM):.1f}")
    return "\n".join(out) + "\n"


def readouts() -> dict[str, str]:
    texts: dict[str, str] = {}
    for chapter, play in verdicts.PLAYS.items():
        for name in ROUTES:
            p = play(name)
            texts[f"weektwo-{chapter}-{name}"] = route_text(chapter, name, p,
                                                           None if chapter == "eight" else verdicts.chapter_days(chapter, name, p))
        p = play("typical")
        found = verdicts.counts(p, verdicts.CHAPTERS[chapter], verdicts.typical_decided(chapter))
        texts[f"weektwo-{chapter}"] = chapter_text(chapter, found, checks2.marks(p, first=1),
                                                   v1.cap_lines(p, verdicts.CHAPTERS[chapter]))
    for name in ROUTES:
        p = fiftythree(name)
        texts[f"weektwo-pacing-{name}"] = pacing.text(name, p, verdicts.chapter_days("fiftythree", name, p))
    for name in ROUTES:
        texts[f"weektwo-turnseven-{name}"] = turn_figures.text(name, thirtynine(name))
    return texts


def route_report(name: str, seed: int, p: DayTwoPlayer, chapter: Later = verdicts.EIGHT) -> None:
    hours = {verdicts.EIGHT.start: HOURS, verdicts.NINE.start: NINE_HOURS, verdicts.ELEVEN.start: ELEVEN_HOURS,
             verdicts.FIFTEEN.start: FIFTEEN_HOURS, verdicts.SIXTEEN.start: SIXTEEN_HOURS,
             verdicts.EIGHTEEN.start: EIGHTEEN_HOURS,
             verdicts.NINETEEN.start: NINETEEN_HOURS,
             verdicts.TWENTYTWO.start: TWENTYTWO_HOURS,
             verdicts.TWENTYTHREE.start: TWENTYTHREE_HOURS,
             verdicts.TWENTYFIVE.start: TWENTYFIVE_HOURS,
             verdicts.TWENTYSEVEN.start: TWENTYSEVEN_HOURS,
             verdicts.TWENTYNINE.start: TWENTYNINE_HOURS,
             verdicts.THIRTY.start: THIRTY_HOURS,
             verdicts.THIRTY_ONE.start: THIRTY_ONE_HOURS,
             verdicts.THIRTY_THREE.start: THIRTY_THREE_HOURS,
             verdicts.THIRTY_SIX.start: THIRTY_SIX_HOURS,
             verdicts.THIRTY_SEVEN.start: THIRTY_SEVEN_HOURS,
             verdicts.THIRTY_EIGHT.start: THIRTY_EIGHT_HOURS,
             verdicts.THIRTY_NINE.start: THIRTY_NINE_HOURS,
             verdicts.FORTY_THREE.start: FORTY_THREE_HOURS,
             verdicts.FORTY_FOUR.start: FORTY_FOUR_HOURS,
             verdicts.FORTY_FIVE.start: FORTY_FIVE_HOURS,
             verdicts.FORTY_SIX.start: FORTY_SIX_HOURS,
             verdicts.FIFTY.start: FIFTY_HOURS,
             verdicts.FIFTY_ONE.start: FIFTY_ONE_HOURS,
             verdicts.FIFTY_TWO.start: FIFTY_TWO_HOURS,
             verdicts.FIFTY_THREE.start: FIFTY_THREE_HOURS}.get(chapter.start, TWELVE_HOURS)
    print(f"\n{name} seed {seed}: hours " + ", ".join(f"{b} {v1.hour(p, b)}" for b in hours))
    print(f"  fights: {fought(p)}")
    print(f"  {abs_band.summary(name, verdicts.days(p, chapter), abs_band.load_pace())}")
    found = verdicts.counts(p, chapter)
    print(f"  {chapter.start} to {chapter.stop}: {len(found)} visits")
    for c in found:
        print(f"    {c.label:>4} gap {c.gap / 3600:5.1f} h  {counters.line(c)}")
    print(absence_line(found))
    print("    unlocks per absence: " + "; ".join(f"{a} {len(u)}" for a, u in verdicts.absences(p, chapter)))
    print("\n".join(v1.cap_lines(p, chapter)))


def line_states(plays: dict[str, DayTwoPlayer]) -> list[str]:
    first = {n: v1.span(p, verdicts.EIGHT)[0] for n, p in plays.items()}
    return [f"\n== {DAY_EIGHT.name}", *lines.report(plays, lines.chapter_keys(DAY_EIGHT), c3.opening3(), first,
                                                    {n: p.landed_at["G2"] for n, p in plays.items()})]


def main(argv: list[str]) -> int:
    seeds = int(argv[argv.index("--seeds") + 1]) if "--seeds" in argv else 1
    names = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] != "--seeds")]
    to_nine, to_eleven, to_twelve, to_fifteen = "--nine" in argv, "--eleven" in argv, "--twelve" in argv, "--fifteen" in argv
    to_sixteen, to_eighteen, to_nineteen = "--sixteen" in argv, "--eighteen" in argv, "--nineteen" in argv
    to_twentytwo, to_twentythree, to_twentyfive = "--twentytwo" in argv, "--twentythree" in argv, "--twentyfive" in argv
    to_twentyseven, to_twentynine, to_thirty = "--twentyseven" in argv, "--twentynine" in argv, "--thirty" in argv
    to_thirtyone, to_thirtythree, to_thirtysix = "--thirtyone" in argv, "--thirtythree" in argv, "--thirtysix" in argv
    to_thirtyseven, to_thirtyeight, to_thirtynine = "--thirtyseven" in argv, "--thirtyeight" in argv, "--thirtynine" in argv
    to_fortythree, to_fortyfour, to_fortyfive = "--fortythree" in argv, "--fortyfour" in argv, "--fortyfive" in argv
    to_fortysix, to_fifty, to_fiftyone = "--fortysix" in argv, "--fifty" in argv, "--fiftyone" in argv
    to_fiftytwo, to_fiftythree = "--fiftytwo" in argv, "--fiftythree" in argv
    for seed in range(seeds):
        for name in names:
            t0 = time.process_time()
            if to_fiftythree:
                route_report(name, seed, fiftythree(name, seed), verdicts.FIFTY_THREE)
            elif to_fiftytwo:
                route_report(name, seed, fiftytwo(name, seed), verdicts.FIFTY_TWO)
            elif to_fiftyone:
                route_report(name, seed, fiftyone(name, seed), verdicts.FIFTY_ONE)
            elif to_fifty:
                route_report(name, seed, fifty(name, seed), verdicts.FIFTY)
            elif to_fortysix:
                route_report(name, seed, fortysix(name, seed), verdicts.FORTY_SIX)
            elif to_fortyfive:
                route_report(name, seed, fortyfive(name, seed), verdicts.FORTY_FIVE)
            elif to_fortyfour:
                route_report(name, seed, fortyfour(name, seed), verdicts.FORTY_FOUR)
            elif to_fortythree:
                route_report(name, seed, fortythree(name, seed), verdicts.FORTY_THREE)
            elif to_thirtynine:
                route_report(name, seed, thirtynine(name, seed), verdicts.THIRTY_NINE)
            elif to_thirtyeight:
                route_report(name, seed, thirtyeight(name, seed), verdicts.THIRTY_EIGHT)
            elif to_thirtyseven:
                route_report(name, seed, thirtyseven(name, seed), verdicts.THIRTY_SEVEN)
            elif to_thirtysix:
                route_report(name, seed, thirtysix(name, seed), verdicts.THIRTY_SIX)
            elif to_thirtythree:
                route_report(name, seed, thirtythree(name, seed), verdicts.THIRTY_THREE)
            elif to_thirtyone:
                route_report(name, seed, thirtyone(name, seed), verdicts.THIRTY_ONE)
            elif to_thirty:
                route_report(name, seed, thirty(name, seed), verdicts.THIRTY)
            elif to_twentynine:
                route_report(name, seed, twentynine(name, seed), verdicts.TWENTYNINE)
            elif to_twentyseven:
                route_report(name, seed, twentyseven(name, seed), verdicts.TWENTYSEVEN)
            elif to_twentyfive:
                route_report(name, seed, twentyfive(name, seed), verdicts.TWENTYFIVE)
            elif to_twentythree:
                route_report(name, seed, twentythree(name, seed), verdicts.TWENTYTHREE)
            elif to_twentytwo:
                route_report(name, seed, twentytwo(name, seed), verdicts.TWENTYTWO)
            elif to_nineteen:
                route_report(name, seed, nineteen(name, seed), verdicts.NINETEEN)
            elif to_eighteen:
                route_report(name, seed, eighteen(name, seed), verdicts.EIGHTEEN)
            elif to_sixteen:
                route_report(name, seed, sixteen(name, seed), verdicts.SIXTEEN)
            elif to_fifteen:
                route_report(name, seed, fifteen(name, seed), verdicts.FIFTEEN)
            elif to_twelve:
                route_report(name, seed, twelve(name, seed), verdicts.TWELVE)
            elif to_eleven:
                route_report(name, seed, eleven(name, seed), verdicts.ELEVEN)
            elif to_nine:
                route_report(name, seed, nine(name, seed), verdicts.NINE)
            else:
                route_report(name, seed, week2(name, seed))
            print(f"  ({time.process_time() - t0:.1f} CPU s)")
    if "--lines" in argv:
        print("\n".join(line_states({n: week2(n) for n in names})))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
