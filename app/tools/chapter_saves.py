"""The saved ends week two's chapters play on from (tests/weektwo/ends.py), written from plays from the start, and the
typical route's heavy-step readings (tools/saves_plan.py plans their parts).

    python tools/chapter_saves.py --write    # from app/, with PYTHONPATH=.: write all of them, each chapter's under its key
    python tools/chapter_saves.py --write babysitter rebased-eight readings-eight-0   # only those parts, by name: a route's
                                                       # ends, typical's rebased saves (they read typical's saved ends) or readings
    python tools/chapter_saves.py --write sharp-2      # a link of a route's chain: reads the link before's ends, or
                                                       # the state its first chapter's piece before left (piece_path)
    python tools/chapter_saves.py --unread-files       # the ends no later chapter plays on from, for the job that
                                                       # uploads them each night; exits 1 if one is missing
    python tools/chapter_saves.py --prune    # delete the directories of keys no chapter has today

A chapter's directory is named by its key (tests/weektwo/keys.py), so a change to what the chapter's play depends on is a
new directory and no save outlives it, while a chapter before the change keeps its own.
CI builds each part in a job of its own from the saves the last nightly cached, writing only the chapters whose key is new
(RECHECK says what becomes of a kept end), since no route's plays and no reading need another; the rebased parts read
typical's saved ends, so they run once typical's part has, and a chain too long for one job is written in links, each
after the one before. Which chapters make a link, a rebased group or a readings part is planned from each chapter's
measured cost (tools/saves_plan.py). Locally, run it to make week two's job fast.
"""
import gc
import os
import shutil
import sys
import time
from pathlib import Path

from tests.weektwo import counters, ends, keys, rebased, verdicts
from tools import saves_plan
from tests.daythree.play.chapter import Later
from tests.dayone.player.beats import target_day
from tests.daytwo.play.player import DAY_S, DayTwoPlayer
from tests.weektwo.routes import BEFORE, SAVED, UNREAD, laters, play_on, played

PLAN = saves_plan.today()
LINKS = {link.part: link for link in PLAN.links}
"""A route's chain in links, by part (`typical-1`): each after the one before, which a link plays on from the saved end of."""
LINKED = frozenset(link.route for link in PLAN.links)
ROUTES = frozenset(name for names in SAVED.values() for name in names) - LINKED
"""Every route with a saved end written whole, in one part named for it."""
REBASED = {g.part: g.chapters for g in PLAN.rebased}
"""typical's rebased saves (ends.rebased_path) by part, each replayed from typical's saved end's decisions, not its play."""
READINGS = {r.part: r.spans for r in (*PLAN.readings, *PLAN.readings_unread)}
PREDICTED = {r.part: r.predicted_s for r in (*PLAN.readings, *PLAN.readings_unread)}
"""Each readings part's predicted seconds, which its open span may grow by only up to saves_plan.LONE_MAX_S."""
PIECES = "pieces"
"""The directory under the saves root for the state a chapter's piece leaves the next link: an artifact, never cached."""
ALL = ROUTES | frozenset(READINGS) | frozenset(REBASED) | frozenset(LINKS)
"""Every part `--write` takes by name."""


def chapters_of(parts: frozenset[str]) -> list[str]:
    """The chapters whose directories `parts` write into, in order."""
    found = {c for c, names in SAVED.items() for n in names if n in parts & ROUTES}
    found |= {c for n in parts & frozenset(LINKS) for c in LINKS[n].chapters}
    found |= {c for n in parts & frozenset(REBASED) for c in REBASED[n]}
    found |= {c for n in parts & frozenset(READINGS) for c, _, _ in READINGS[n]}
    return [c for c in keys.ORDER if c in found]


RECHECK = "ASHFALL_RECHECK"
"""Set (by CI everywhere but a pull request's full run): a link plays each end it keeps again, an unread end included, and
holds it to the saved one (`recheck`), at a write's cost. Unset, a kept end is trusted to its key and only loaded where
the next chapter plays on from it. The recheck guards the keys and the harness: a module a key wrongly leaves out shows."""


def present(path: Path) -> bool:
    """Whether `path` was written under today's key (its directory is named by it) and need not be written again."""
    if path.exists():
        print(f"event=chapter_saves.kept file={path.name}", flush=True)
    return path.exists()


def prune(root: Path) -> list[str]:
    """Delete the directories under `root` that no chapter's key names today, keeping PIECES, and in the chapters' kept
    ones the readings and rebased saves derived by other code than today's (keys.derived), and the rebased saves written
    under other rules than today's (ends.rebased_prefix); the names removed."""
    keyed = {ends.key(c) for c in keys.ORDER}
    gone = sorted(d.name for d in root.iterdir() if d.is_dir() and d.name not in keyed | {PIECES}) if root.is_dir() else []
    for name in gone:
        shutil.rmtree(root / name)
    current = tuple(ends.rebased_prefix() if kind == "rebased" else f"{kind}-{keys.derived(kind)}-" for kind in keys.DERIVED)
    stale = sorted(f for name in keyed if (root / name).is_dir() for f in (root / name).iterdir()
                   if f.name.startswith(tuple(f"{kind}-" for kind in keys.DERIVED)) and not f.name.startswith(current))
    for f in stale:
        f.unlink()
    return gone + [f"{f.parent.name}/{f.name}" for f in stale]


def put(path: Path, data: bytes | str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data) if isinstance(data, bytes) else path.write_text(data)


def write(parts: frozenset[str] = ALL) -> int:
    """The saves of `parts`."""
    unknown = parts - ALL
    if unknown:
        print(f"no saved part {sorted(unknown)}: {sorted(ALL)}", file=sys.stderr)
        return 2
    write_ends(parts & ROUTES)
    for name in (n for n in LINKS if n in parts):
        if not write_link(name):
            return 1
    for name in sorted(parts & frozenset(REBASED)):
        write_rebased(name)
    for name in sorted(parts & frozenset(READINGS)):
        if not write_readings(name):
            return 1
    for chapter in chapters_of(parts):
        put(ends.manifest(chapter), ends.manifest_json(chapter))
    print(f"event=chapter_saves.write chapters={','.join(chapters_of(parts))} root={ends.root()}")
    return 0


def write_ends(routes: frozenset[str]) -> None:
    for chapter, names in SAVED.items():
        for name in (n for n in names if n in routes and not present(ends.player_path(chapter, n))):
            started = time.process_time()
            write_end(chapter, name, played(chapter, name), started)


def write_end(chapter: str, name: str, p: DayTwoPlayer, started: float) -> None:
    data = ends.dump(p)
    put(ends.player_path(chapter, name), data)
    put(ends.days_path(chapter, name), ends.days_json(verdicts.days_at_end(BEFORE.get(chapter), name, p)))
    print(f"event=chapter_saves.player chapter={chapter} route={name} bytes={len(data)} "
          f"cpu_s={time.process_time() - started:.1f}", flush=True)


def frozen(p: DayTwoPlayer) -> DayTwoPlayer:
    """`p`, a saved end just loaded to be played on or read, with everything alive parked out of the collector's reach:
    the play then never walks the save's objects (measured at about 8% of a late chapter's play)."""
    gc.collect()
    gc.freeze()
    return p


def write_link(name: str) -> bool:
    """Link `name`'s ends: played from the start for the first link, else on from the saved end before its first (or the
    state the piece before left). An end kept under today's key is played again and held to the play (`recheck`) under
    RECHECK, as the week-two tests read it as the chapter's play (routes.own_end); unset, all its pieces are skipped and
    the next chapter loads it. A piece but the last stops at its `boundary`, and one ending the link leaves its state
    (piece_path). False, with the link stopped, at the first end that differs."""
    link = LINKS[name]
    route, items = link.route, link.items()
    p: DayTwoPlayer | None = None
    for k, (chapter, (i, n)) in enumerate(items):
        started = time.process_time()
        if (saved := present(ends.player_path(chapter, route))) and not os.environ.get(RECHECK):
            p = None
            continue
        kept = i == n and saved
        if chapter == "week1":
            p = ends.load(chapter, route, laters(chapter, route)) if kept else played(chapter, route)
        else:
            later = laters(chapter, route)
            if p is None:
                p = frozen(ends.load_from(piece_path(chapter, route, i - 1, n), later) if i > 1
                           else ends.load(BEFORE[chapter], route, laters(BEFORE[chapter], route)))
            p = play_on(p, later, until=boundary(p, later, i, n), resume=i > 1)
        if i < n:
            if k == len(items) - 1:
                write_piece(chapter, route, i, n, p, started)
            continue
        if not kept:
            write_end(chapter, route, p, started)
        elif chapter != "week1" and not recheck(chapter, route, p, started, time.process_time() - started):
            return False
    return True


def piece_path(chapter: str, route: str, i: int, n: int) -> Path:
    """Where piece `i` of `n` of the route's play through `chapter` leaves its state, under the chapter's key."""
    return ends.root() / PIECES / f"{ends.key(chapter)}-{chapter}-{route}-{i}of{n}.pickle.xz"


def boundary(p: DayTwoPlayer, later: tuple[Later, ...], i: int, n: int) -> int | None:
    """Where piece `i` of `n` stops: before the first visit starting at or after `i`/`n` of the way from the target day of
    the chapter's first beat to its stop beat's (beats.yaml), the save's time; None for the last piece, which plays to the
    end. Content times, not the play's, so every piece of one chapter finds the same boundaries."""
    if i == n:
        return None
    assert p.after is not None
    first, stop = target_day(later[-1].start), target_day(later[-1].stop)
    return p.after.end_at + first * DAY_S + (stop - first) * DAY_S * i // n


def write_piece(chapter: str, route: str, i: int, n: int, p: DayTwoPlayer, started: float) -> None:
    """The state piece `i` of `n` stopped at, for the link with the next piece; its `cpu_s` is the piece's cost
    (tools/ci_costs.py adds the pieces of an end, the last being its end's line)."""
    put(piece_path(chapter, route, i, n), ends.dump(p))
    print(f"event=chapter_saves.piece chapter={chapter} route={route} piece={i} of={n} "
          f"cpu_s={time.process_time() - started:.1f}", flush=True)


def recheck(chapter: str, route: str, p: DayTwoPlayer, started: float, play_s: float) -> bool:
    """Whether `p`, the chapter just played on the route (in `play_s`), is the end saved for it (ends.differs), logged
    either way. Load and comparison cost less than a fresh end's dump (day thirty-nine sharp, locally: 13 s against 20 s),
    so the table's figure for a written end covers it. Week one's ends are held to its play in tests/weekone_saved."""
    stale = ends.differs(p, ends.load(chapter, route, laters(chapter, route)))
    print(f"event=chapter_saves.recheck chapter={chapter} route={route} cpu_s={time.process_time() - started:.1f} "
          f"play_s={play_s:.1f} same={0 if stale else 1}", flush=True)
    if stale:
        print(f"event=chapter_saves.stale chapter={chapter} route={route} differs={','.join(stale)} rewrite={ends.REWRITE!r}",
              file=sys.stderr, flush=True)
    return not stale


def unread_files() -> list[Path]:
    """The player files of the ends no later chapter plays on from (routes.UNREAD), which the chains' last links write."""
    return [ends.player_path(c, n) for c, names in UNREAD.items() for n in names]


def write_rebased(name: str) -> None:
    for chapter in (c for c in REBASED[name] if not present(ends.rebased_path(c))):
        started = time.process_time()
        saved = ends.load(chapter, "typical", laters(chapter, "typical"))
        text = ends.rebased_json(rebased.written(chapter, saved))
        put(ends.rebased_path(chapter), text)
        print(f"event=chapter_saves.rebased chapter={chapter} bytes={len(text)} "
              f"cpu_s={time.process_time() - started:.1f}", flush=True)


def typical_through(chapter: str) -> DayTwoPlayer:
    """typical's play through `chapter` from its saved end (the newest chapter's is unread, its readings parts running
    after it is collected), else on from the saved end of the chapter before, without replaying the chapters before."""
    unread = "typical" in UNREAD.get(chapter, ()) and ends.player_path(chapter, "typical").exists()
    print(f"event=chapter_saves.typical_end chapter={chapter} "
          f"from={'saved' if 'typical' in SAVED.get(chapter, ()) else 'unread' if unread else 'played'}", flush=True)
    if "typical" in SAVED.get(chapter, ()) or unread:
        return ends.load(chapter, "typical", laters(chapter, "typical"))
    before = frozen(ends.load(BEFORE[chapter], "typical", laters(BEFORE[chapter], "typical")))
    return play_on(before, laters(chapter, "typical"))


def write_readings(name: str) -> bool:
    """The readings part `name`: each span's heavy steps of typical's play through its chapter, read one by one, a file
    each, so a part split differently leaves no file behind. A span logs the chapter's heavy-step count and how many fall
    in it (`steps=0` past the play's), which resizes the table (tools/ci_costs.py). False, before reading, when an open
    span's steps past the table's count would carry the part past saves_plan.LONE_MAX_S, so the planner splits it."""
    table = saves_plan.load()
    for chapter, first, after in READINGS[name]:
        wanted = range(first, after if after is not None else saves_plan.heavy_count(table, chapter))
        if all(present(ends.readings_path(chapter, i)) for i in wanted):
            continue
        p, later = typical_through(chapter), verdicts.CHAPTERS[chapter]
        steps = {v.label: v.steps for v in verdicts.chapter_visits(p, later)}
        heavy = verdicts.heavy_steps(p, later)
        print(span_line(name, chapter, len(heavy), first, len(heavy[first:after])), flush=True)
        if after is None and saves_plan.open_span_s(table, PREDICTED.get(name, 0), chapter, len(heavy)) > saves_plan.LONE_MAX_S:
            print(f"event=chapter_saves.undercounted part={name} chapter={chapter} table={saves_plan.heavy_count(table, chapter)} "
                  f"heavy={len(heavy)} fix=set the chapter's readings row in tools/ci_costs.json to heavy= steps",
                  file=sys.stderr, flush=True)
            return False
        frozen(p)
        for i, (label, k) in enumerate(heavy[first:after], first):
            if ends.readings_path(chapter, i).exists():
                continue
            started = time.process_time()
            decides = counters.decides(steps[label][k], p.rules)
            put(ends.readings_path(chapter, i), ends.readings_json({(label, k): decides}))
            print(f"event=chapter_saves.reading part={name} chapter={chapter} index={i} step={label}:{k} "
                  f"cpu_s={time.process_time() - started:.1f}", flush=True)
    return True


def span_line(part: str, chapter: str, heavy: int, first: int, steps: int) -> str:
    """What a readings span logs before its readings: the chapter's heavy-step count and how many fall in the span."""
    return f"event=chapter_saves.readings part={part} chapter={chapter} heavy={heavy} first={first} steps={steps}"


HASH_SEED = "0"
"""A pickled set lists its items in hash order, which differs per process unless the seed is fixed: under one seed an
unchanged play is rewritten byte for byte, so a rewrite changes only the ends whose play changed."""


def main(argv: list[str]) -> int:
    if argv[:1] == ["--write"] and os.environ.get("PYTHONHASHSEED") != HASH_SEED:
        os.execve(sys.executable, [sys.executable, *sys.argv], {**os.environ, "PYTHONHASHSEED": HASH_SEED})
    if argv == ["--prune"]:
        print(f"event=chapter_saves.prune removed={','.join(prune(ends.root())) or 'none'}")
        return 0
    if argv == ["--unread-files"]:
        files = unread_files()
        missing = [f.name for f in files if not f.exists()]
        print("\n".join(str(f) for f in files if f.exists()))
        if missing:
            print(f"event=chapter_saves.unread_missing files={','.join(missing)}", file=sys.stderr)
        return 1 if missing else 0
    if argv[:1] == ["--write"]:
        return write(frozenset(argv[1:]) or ALL)
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
