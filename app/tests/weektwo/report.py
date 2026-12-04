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
    python -m tests.weektwo.report typical --nine     # through day nine instead, with its absences' unlocks; any
                                                      # chapter's name (keys.ORDER) the same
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
from tests.weektwo.readouts import landings
from tests.weektwo.checks import chapter_checks
from tests.weektwo.routes import NINE_PUSH_ROUTES, from_saved, thirtynine, week2

HOURS = {verdicts.CHAPTERS[c].start: tuple(str(b) for b in chapter_checks.row(c)["hours"]) for c in verdicts.CHAPTERS}
"""The beats whose landing hours each chapter's report prints, by the beat it starts at (checks/chapters.toml `hours`)."""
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


def visit_text(chapter: str, p: DayTwoPlayer, found: list[counters.Counts], marked: dict[str, str]) -> str:
    """A chapter's visit readout on typical (weekone/report.py chapter_text), with what its new cards bring to decide
    (landings.py) above the cap loss."""
    later = verdicts.CHAPTERS[chapter]
    return chapter_text(chapter, found, marked, [landings.line(landings.landed(p, later), found), *v1.cap_lines(p, later)])


def readouts() -> dict[str, str]:
    texts: dict[str, str] = {}
    for chapter, play in verdicts.PLAYS.items():
        for name in ROUTES:
            p = play(name)
            texts[f"weektwo-{chapter}-{name}"] = route_text(chapter, name, p,
                                                           None if chapter == "eight" else verdicts.chapter_days(chapter, name, p))
        p = play("typical")
        found = verdicts.counts(p, verdicts.CHAPTERS[chapter], verdicts.typical_decided(chapter))
        texts[f"weektwo-{chapter}"] = visit_text(chapter, p, found, checks2.marks(p, first=1))
    for name in ROUTES:
        p = from_saved(chapter_checks.EDGE, name)
        texts[f"weektwo-pacing-{name}"] = pacing.text(name, p, verdicts.chapter_days(chapter_checks.EDGE, name, p))
    for name in ROUTES:
        texts[f"weektwo-turnseven-{name}"] = turn_figures.text(name, thirtynine(name))
    return texts


def route_report(name: str, seed: int, p: DayTwoPlayer, chapter: Later = verdicts.EIGHT) -> None:
    hours = HOURS.get(chapter.start, HOURS[verdicts.TWELVE.start])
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
    to = next((c for c in reversed(verdicts.CHAPTERS) if f"--{c}" in argv and c != "eight"), None)
    for seed in range(seeds):
        for name in names:
            t0 = time.process_time()
            if to is None:
                route_report(name, seed, week2(name, seed))
            else:
                route_report(name, seed, from_saved(to, name, seed), verdicts.CHAPTERS[to])
            print(f"  ({time.process_time() - t0:.1f} CPU s)")
    if "--lines" in argv:
        print("\n".join(line_states({n: week2(n) for n in names})))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
