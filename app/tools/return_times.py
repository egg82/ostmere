"""How long a return takes: this tree beside its merge-base, on the towns kept in tests/game/returns/, one per stretch.

Run from app/, with DATABASE_URL (a migrated database) and the catalogue compiled in both trees:

    python -m tools.return_times BASE_APP_DIR     # the table, to stdout and the job's summary
    python -m tools.return_times BASE_APP_DIR --away 1,7,60   # with the sixty days that CI has no time for
    python -m tools.return_times --make           # play the towns anew with the driver (about ten minutes)

A town is put in a row of its own, the clock set that many days past it, and the page's open is posted until it has caught up.
The time is the wall seconds over those requests, which is what a player waits; the two trees are timed at once, a process each,
so that a busy machine slows both. The towns are read as a player's save
is, older formats too: one that this tree can't read wants a step in game/versions.py, not towns made anew.

It is a readout: no time and no ratio fails it. Exit 2 is a run that measured nothing: a town that is not there or that this
tree can't open, or a visit that moved no time. A base that can't be measured leaves its column empty. This file is copied into
the base tree, so both sides are timed by the same code.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
TOWNS = APP / "tests/game/returns"
STRETCHES = ("i-1", "i-2", "i-3")
AWAY_DAYS = (1, 7)
"""Sixty days take minutes a town, and the job has five."""
DAY = 86_400


class NothingMeasured(Exception):
    pass


def town_files(towns: Path = TOWNS) -> dict[str, Path]:
    found = {s: towns / f"{s}.save" for s in STRETCHES}
    missing = [s for s, path in found.items() if not path.is_file()]
    if missing:
        raise NothingMeasured(f"no kept town of {', '.join(missing)} in {towns}: python -m tools.return_times --make")
    return found


def moved(before: int, after: int, away_s: int) -> None:
    """A return that did not play the whole time away was not measured."""
    if after - before < away_s:
        raise NothingMeasured(f"a visit after {away_s} s away moved the town {after - before} s")


def measure(towns: Path, away_days: tuple[int, ...]) -> dict[str, float]:
    """This process's tree: wall seconds of each town's return after each time away, by "stretch/days"."""
    from fastapi.testclient import TestClient
    from sqlalchemy import update

    from ashfall_app.accounts.cookies import SESSION
    from ashfall_app.db.tables import towns as rows
    from ashfall_app.game.save import decode
    from ashfall_app.main import create_app
    from tests.fake_clock import FakeClock

    os.environ.setdefault("ASHFALL_RATE_KEY", "return-times")
    files, clock, found = town_files(towns), FakeClock(datetime.now(UTC)), dict[str, float]()
    app = create_app(clock)
    with TestClient(app, base_url="https://testserver", headers={"Origin": "https://testserver"}) as client:
        r = client.post("/api/town", json={"second_of_day": 0})
        r.raise_for_status()
        engine = app.state.db.engine
        account = app.state.services.accounts.who(client.cookies[SESSION]).account_id   # by its session: the other side may start in the same second
        for stretch, path in files.items():
            state = path.read_text()
            save = decode(state)
            for days in away_days:
                away = days * DAY
                with engine.begin() as conn:
                    conn.execute(update(rows).where(rows.c.account_id == account).values(
                        state=state, actions=save.actions, game_time=save.economy.time,
                        started_at=clock() - timedelta(seconds=save.economy.time + away), written_at=clock()))
                t0, reached = time.perf_counter(), None
                while True:
                    r = client.post("/api/town/open", json={"arriving": True})
                    r.raise_for_status()
                    reply = r.json()
                    if reply["kind"] != "catching_up":
                        break
                    if reply["reached_at"] == reached:
                        raise NothingMeasured(f"{stretch}, {days} days: catching up stopped moving")
                    reached = reply["reached_at"]
                took = found[f"{stretch}/{days}"] = time.perf_counter() - t0
                moved(save.economy.time, app.state.services.towns.stored(account).economy.time, away)
                print(f"event=return_times.visit town={stretch} days={days} took_s={took:.2f} tree={APP}", file=sys.stderr, flush=True)
    return found


def run_on(app: Path, towns: Path, away: str) -> dict[str, float]:
    """`measure` in a process of its own on `app`'s tree."""
    out = subprocess.run([sys.executable, "-m", "tools.return_times", "--measure", str(towns), "--away", away], cwd=app,
                         env={**os.environ, "PYTHONPATH": str(app)}, stdout=subprocess.PIPE, text=True, check=False)
    if out.returncode != 0:
        raise NothingMeasured(f"the measuring process on {app} ended {out.returncode}")
    found: dict[str, float] = json.loads(out.stdout.strip().splitlines()[-1])
    return found


def table(base: dict[str, float] | None, head: dict[str, float]) -> str:
    lines = ["### Seconds for a return", "", "| town | days away | base | this build | ratio |", "|---|---|---|---|---|"]
    for key, seconds in head.items():
        stretch, days = key.split("/")
        was = None if base is None else base.get(key)
        before, ratio = ("not measured", "not measured") if was is None else (f"{was:.2f}", f"{seconds / was:.2f}")
        lines.append(f"| {stretch} | {days} | {before} | {seconds:.2f} | {ratio} |")
    return "\n".join(lines) + "\n"


def compare(base_app: Path, away: str) -> str:
    town_files()
    shutil.copyfile(__file__, base_app / "tools" / "return_times.py")
    with ThreadPoolExecutor(2) as both:
        was, now = both.submit(run_on, base_app, TOWNS, away), both.submit(run_on, APP, TOWNS, away)
        head = now.result()
        try:
            base = was.result()
        except NothingMeasured as ex:
            print(f"event=return_times.base_not_measured why=\"{ex}\"", file=sys.stderr)
            base = None
    return table(base, head)


def make(out: Path) -> None:
    """The driver plays to the last stretch's end; the save it keeps at each end is that stretch's town."""
    with tempfile.TemporaryDirectory() as made:
        subprocess.run([sys.executable, "-m", "tools.drive", "run", made, "--until", STRETCHES[-1]], cwd=APP, check=True)
        out.mkdir(parents=True, exist_ok=True)
        for stretch in STRETCHES:
            shutil.copyfile(Path(made) / f"end-{stretch}.save", out / f"{stretch}.save")


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m tools.return_times")
    parser.add_argument("base", nargs="?", type=Path, help="the merge-base's app/ directory")
    parser.add_argument("--make", action="store_true", help="play the kept towns anew")
    parser.add_argument("--measure", type=Path, help="(its own child) time this tree on the towns there")
    parser.add_argument("--away", default=",".join(map(str, AWAY_DAYS)), help="days away, with commas")
    args = parser.parse_args()
    if args.make:
        make(TOWNS)
        return 0
    try:
        if args.measure:
            print(json.dumps(measure(args.measure, tuple(map(int, args.away.split(","))))))
            return 0
        if args.base is None:
            parser.error("name the base's app/ directory")
        t0 = time.monotonic()
        print("event=return_times.start", flush=True)
        found = compare(args.base.resolve(), args.away)
    except NothingMeasured as ex:
        print(f"event=return_times.nothing_measured why=\"{ex}\"", file=sys.stderr)
        return 2
    print(found)
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(summary, "a") as out:
            out.write(found)
    print(f"event=return_times.end rows={found.count(chr(10)) - 4} took_s={time.monotonic() - t0:.1f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
