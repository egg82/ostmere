"""The saved ends week two's chapters play on from (tests/weektwo/ends.py), written from plays from the start, and the
typical route's heavy-step readings (tools/saves_plan.py plans their parts).

    python tools/chapter_saves.py --write    # from app/, with PYTHONPATH=.: write all of them, each chapter's under its key
    python tools/chapter_saves.py --write babysitter rebased-eight readings-eight-0   # only those parts, by name: a route's
                                                       # ends, typical's rebased saves (they read typical's saved ends) or readings
    python tools/chapter_saves.py --write sharp-2      # a link of a route's chain: reads the link before's ends
    python tools/chapter_saves.py --write unread-fiftythree-typical   # an unread part: ends no later chapter plays on from
    python tools/chapter_saves.py --unread-files [PART ...]   # their paths (every unread part's by default), for the
                                                       # jobs that upload them; exits 1 if one is missing
    python tools/chapter_saves.py --prune    # delete the directories of keys no chapter has today

A chapter's directory is named by its key (tests/weektwo/keys.py), so a change to what the chapter's play depends on is a
new directory and no save outlives it, while a chapter before the change keeps its own.
CI builds each part in a job of its own (it starts from the saves the last nightly cached, and writes only the chapters whose key is new; a link plays its kept
ends again and fails on one that differs, so a cache hit costs what a write does), since no route's plays and no reading
need another; the rebased parts read typical's saved ends, so they run once typical's part has, and a chain too long for
one job is written in links, each after the one before. Which chapters make a link, a rebased group or a readings part is
planned from each chapter's measured cost (tools/saves_plan.py). Locally, run it to make week two's job fast.
"""
import gc
import os
import shutil
import sys
import time
from pathlib import Path

from tests.weektwo import counters, ends, keys, rebased, verdicts
from tools import saves_plan
from tests.daytwo.play.player import DayTwoPlayer
from tests.weektwo.routes import BEFORE, SAVED, UNREAD, laters, play_on, played

PLAN = saves_plan.today()
LINKS = {link.part: link for link in PLAN.links}
"""A route's chain in links, by part (`typical-1`): each after the one before, which a link plays on from the saved end of."""
LINKED = frozenset(link.route for link in PLAN.links)
ROUTES = frozenset(name for names in SAVED.values() for name in names) - LINKED
"""Every route with a saved end written whole, in one part named for it."""
REBASED = {g.part: g.chapters for g in PLAN.rebased}
"""typical's rebased saves (ends.rebased_path), by part: each chapter's save, replayed from the decisions of typical's
saved end at it, so a part needs typical's ends and not typical's play from the start."""
READINGS = {r.part: r.spans for r in (*PLAN.readings, *PLAN.readings_unread)}
PREDICTED = {r.part: r.predicted_s for r in (*PLAN.readings, *PLAN.readings_unread)}
"""Each readings part's predicted seconds, which its open span may grow by only up to saves_plan.LONE_MAX_S."""
UNREAD_PARTS = {u.part: u.ends for u in PLAN.unread}
"""The ends of the chapters no later chapter plays on from (routes.UNREAD), which no link writes: the newest chapter's,
which the design reads. Each (chapter, route) end is played on from the saved end of the chapter before it."""
ALL = ROUTES | frozenset(READINGS) | frozenset(REBASED) | frozenset(LINKS) | frozenset(UNREAD_PARTS)
"""Every part `--write` takes by name."""


def chapters_of(parts: frozenset[str]) -> list[str]:
    """The chapters whose directories `parts` write into, in order."""
    found = {c for c, names in SAVED.items() for n in names if n in parts & ROUTES}
    found |= {c for n in parts & frozenset(LINKS) for c in link_chapters(n)}
    found |= {c for n in parts & frozenset(REBASED) for c in REBASED[n]}
    found |= {c for n in parts & frozenset(READINGS) for c, _, _ in READINGS[n]}
    found |= {c for n in parts & frozenset(UNREAD_PARTS) for c, _ in UNREAD_PARTS[n]}
    return [c for c in keys.ORDER if c in found]


def present(path: Path) -> bool:
    """Whether `path` was written under today's key (its directory is named by it) and need not be written again."""
    if path.exists():
        print(f"event=chapter_saves.kept file={path.name}", flush=True)
    return path.exists()


def prune(root: Path) -> list[str]:
    """Delete the directories under `root` that no chapter's key names today; the names removed."""
    wanted = {ends.key(c) for c in keys.ORDER}
    gone = sorted(d.name for d in root.iterdir() if d.is_dir() and d.name not in wanted) if root.is_dir() else []
    for name in gone:
        shutil.rmtree(root / name)
    return gone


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
    for name in (n for n in UNREAD_PARTS if n in parts):
        if not write_unread(name):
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
    print(f"event=chapter_saves.player chapter={chapter} route={name} bytes={len(data)} "
          f"cpu_s={time.process_time() - started:.1f}", flush=True)


def link_chapters(name: str) -> list[str]:
    """The chapters link `name` writes the route's ends of, in order."""
    return list(LINKS[name].chapters)


def frozen(p: DayTwoPlayer) -> DayTwoPlayer:
    """`p`, a saved end just loaded to be played on or read, with everything alive parked out of the collector's reach:
    the play then never walks the save's objects (measured at about 8% of a late chapter's play)."""
    gc.collect()
    gc.freeze()
    return p


def write_link(name: str) -> bool:
    """Link `name`'s ends: played from the start for the first link, else on from the saved end before its first. An end
    already saved under today's key is played again and held to the play (`recheck`): the week-two tests read it as the
    chapter's play (tests/weektwo/routes.py `own_end`), and the key covers only the inputs it names. False, with the
    link stopped, at the first end that differs."""
    route = LINKS[name].route
    p: DayTwoPlayer | None = None
    for chapter in link_chapters(name):
        started = time.process_time()
        kept = present(ends.player_path(chapter, route))
        if chapter == "week1":
            p = ends.load(chapter, route, laters(chapter, route)) if kept else played(chapter, route)
        else:
            if p is None:
                p = frozen(ends.load(BEFORE[chapter], route, laters(BEFORE[chapter], route)))
            p = play_on(p, laters(chapter, route))
        if not kept:
            write_end(chapter, route, p, started)
        elif chapter != "week1" and not recheck(chapter, route, p, started, time.process_time() - started):
            return False
    return True


def recheck(chapter: str, route: str, p: DayTwoPlayer, started: float, play_s: float) -> bool:
    """Whether `p`, the chapter just played on the route (in `play_s`), is the end saved for it (ends.differs); logged
    either way, `cpu_s` with the load and the comparison. That costs less than the write a fresh end pays instead (day
    thirty-nine sharp's end, locally: 9 s to load and 4 s to compare, 20 s to dump), so the table's figure for a written
    end (tools/ci_costs.py) covers a recheck, which counts as the same end. Week one's saved ends are held to week one's
    own play elsewhere (tests/weekone_saved)."""
    stale = ends.differs(p, ends.load(chapter, route, laters(chapter, route)))
    print(f"event=chapter_saves.recheck chapter={chapter} route={route} cpu_s={time.process_time() - started:.1f} "
          f"play_s={play_s:.1f} same={0 if stale else 1}", flush=True)
    if stale:
        print(f"event=chapter_saves.stale chapter={chapter} route={route} differs={','.join(stale)} rewrite={ends.REWRITE!r}",
              file=sys.stderr, flush=True)
    return not stale


def unread_files(parts: frozenset[str] | None = None) -> list[Path]:
    """The player files of the ends of the unread `parts` (all of them by default)."""
    return [ends.player_path(c, n) for part, pairs in UNREAD_PARTS.items() if parts is None or part in parts for c, n in pairs]


def write_unread(part: str) -> bool:
    """The ends of unread `part`, each played on from its route's saved end of the chapter before; one already saved
    under today's key is played again and held to the play (`recheck`), as a link's is: the week-two tests read it as the
    chapter's play (tests/weektwo/routes.py `own_end`). False at the first that differs."""
    for chapter, name in UNREAD_PARTS[part]:
        started = time.process_time()
        kept = present(ends.player_path(chapter, name))
        before = frozen(ends.load(BEFORE[chapter], name, laters(BEFORE[chapter], name)))
        p = play_on(before, laters(chapter, name))
        if not kept:
            write_end(chapter, name, p, started)
        elif not recheck(chapter, name, p, started, time.process_time() - started):
            return False
    return True


def write_rebased(name: str) -> None:
    for chapter in (c for c in REBASED[name] if not present(ends.rebased_path(c))):
        started = time.process_time()
        saved = ends.load(chapter, "typical", laters(chapter, "typical"))
        text = ends.rebased_json(rebased.written(chapter, saved))
        put(ends.rebased_path(chapter), text)
        print(f"event=chapter_saves.rebased chapter={chapter} bytes={len(text)} "
              f"cpu_s={time.process_time() - started:.1f}", flush=True)


def typical_through(chapter: str) -> DayTwoPlayer:
    """typical's play through `chapter` from its saved end: a link's, or an unread part's for the newest chapter (its
    readings parts run after that part), else on from the saved end of the chapter before: the play without replaying
    the chapters before."""
    unread = "typical" in UNREAD.get(chapter, ()) and ends.player_path(chapter, "typical").exists()
    print(f"event=chapter_saves.typical_end chapter={chapter} "
          f"from={'saved' if 'typical' in SAVED.get(chapter, ()) else 'unread' if unread else 'played'}", flush=True)
    if "typical" in SAVED.get(chapter, ()) or unread:
        return ends.load(chapter, "typical", laters(chapter, "typical"))
    before = frozen(ends.load(BEFORE[chapter], "typical", laters(BEFORE[chapter], "typical")))
    return play_on(before, laters(chapter, "typical"))


def write_readings(name: str) -> bool:
    """The readings part `name`: each span's heavy steps of typical's play through its chapter, read one by one, each
    reading in a file of its own, so a part split differently later leaves no file behind. Each span logs the chapter's
    heavy-step count and how many of them fall in it (`steps=0` when the table counts more than the play has); the table
    is resized from that count (tools/ci_costs.py). False, before reading, when an open span's steps past the table's count
    would carry the part past saves_plan.LONE_MAX_S: the chapter's row then needs that count, so the planner splits it."""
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
    if argv[:1] == ["--unread-files"]:
        unknown = set(argv[1:]) - set(UNREAD_PARTS)
        if unknown:
            print(f"no unread part {sorted(unknown)}: {sorted(UNREAD_PARTS)}", file=sys.stderr)
            return 2
        files = unread_files(frozenset(argv[1:]) or None)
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
