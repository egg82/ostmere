"""Send random players through the sheets and say which lines none of them met.

An act is walked from where the players ended the act before it, so a check costs what its own acts cost. Walked acts are
kept in a cache named by the content of their sheets and of this reader: an act is walked again only when it, an earlier
act or the reader has changed.

No load is laid on drying_wall here: no wood is counted, so dry wood never runs out.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass
from itertools import groupby
from multiprocessing import get_context
from pathlib import Path

import sheet_conditions as conditions
from sheet_model import Record, Run, Sheet, change_of, settings_of, story_order
from sheet_play import Table
from sheet_words import holds

RUNS = 400
VISITS = 30
"""Visits a random player has for a sheet that doesn't say its own `visits`."""
USUAL, FEWEST = 100, 100
"""An act with a sheet that says its `visits` is walked by fewer players, for as many visits as RUNS players of the USUAL number would make,
but never by fewer than FEWEST."""
CACHE = Path.home() / ".cache/reset-sheets"
CACHE_DAYS = 2
JOBS = max(1, min(8, (os.cpu_count() or 2) // 2))
"""Processes a check walks with: half the machine at most, since several checks often run at once."""


@dataclass
class Walked:
    """What the random players did in one act."""

    said: set[str]
    ended: int
    ends: list[Record]
    """The runs that reached the act's end, for the next act to start from."""


def acts(sheets: list[Sheet]) -> list[list[Sheet]]:
    return [list(group) for _, group in groupby(sheets, key=lambda s: story_order(s.id)[0])]


def visits_in(act: list[Sheet]) -> int:
    """The most visits a random player has in an act."""
    return sum(s.head.get("visits", VISITS) for s in act)


def players(act: list[Sheet], runs: int) -> int:
    """How many of `runs` random players walk this act."""
    return min(runs, max(FEWEST, runs * USUAL // visits_in(act))) if any("visits" in s.head for s in act) else runs


def walk(sheets: list[Sheet], seed: int, run: Run | None = None, act: list[Sheet] | None = None) -> Run:
    """One random player to the end of the last sheet, who may answer late or never, change answers, send anybody who can
    go, move a card's setting, put one card off, leave another after its first stage, and go away. `act` is the part of the sheets walked here."""
    act, run = act or sheets, run or Run()
    rng, moves = random.Random(f"{seed} {act[0].id}"), random.Random(f"settings {seed} {act[0].id}")
    mine = [c["id"] for s in act for c in s["play"]]
    # Every other player leaves one card after its first stage. They take the cards in turn, so none is missed as the list grows.
    dropped = mine[seed // 2 % len(mine)] if seed % 2 else None
    order = [c["id"] for s in sheets for c in s["play"]]
    rng.shuffle(order)
    lazy = rng.random()
    shunned = rng.choice(mine) if rng.random() < 0.3 else None
    visits, table = visits_in(act), Table(sheets, run)
    for n in range(visits):
        table.fresh()
        _answer(table, rng, lazy)
        away = rng.choice((3, 5, 14, 60)) if rng.random() < 0.08 else 0
        _send(table, rng, lazy)
        _set(table, moves)
        table.visit([c for c in order if rng.random() > lazy / 2 and (c != shunned or n > visits / 2)
                     and not (c == dropped and run.stages.get(c))], away)
        _odd(table, rng)
        if holds(sheets[-1].head["ends"], run) and rng.random() < 0.3:
            break
    return run


def one_visit(table: Table, rng: random.Random, lazy: float, order: list[str], away: int) -> None:
    """One visit by somebody who does every job, for the players of `sheet_regulars`."""
    table.fresh()
    _answer(table, rng, lazy)
    _send(table, rng, lazy)
    _set(table, rng)
    table.visit(order, away)
    _odd(table, rng)


def _answer(table: Table, rng: random.Random, lazy: float) -> None:
    for offer in list(table.every("offers")):
        change, open_now = change_of(offer), offer["id"] in table.run.asked
        if not open_now and not (table.run.value("state", offer["id"]) and holds(change["until"], table.run)):
            continue
        answers: list[Record] = offer["answers"] if open_now else change["answers"]
        able: list[str] = [a["id"] for a in answers if holds(a.get("when", "always"), table.run)]
        if able and rng.random() > (lazy if open_now else 0.8):
            table.answer(offer["id"], rng.choice(able))


def _send(table: Table, rng: random.Random, lazy: float) -> None:
    """Somebody who can go is picked for each open job, though a job that waits for the player may be left waiting."""
    for card in table.cards():
        if not isinstance(card["who"], str) and card["id"] not in table.run.sent:
            party: Record = card["who"]
            able, least = table.able(party), party.get("least", 1)
            if "waits" in party and rng.random() < lazy:
                continue
            alone = [p for p in able if p in party.get("alone", [])]
            if alone and rng.random() < 0.25:
                table.send(card["id"], alone[:1])
            elif len(able) >= least:
                table.send(card["id"], rng.sample(able, rng.randint(least, min(table.places(party), len(able)))))


def _set(table: Table, moves: random.Random) -> None:
    """A card's setting is moved now and then, by dice of its own."""
    for card in table.cards():
        for s in settings_of(card):
            if moves.random() < 0.2:
                table.run.put({s["state"]: moves.choice(table.values(s))})


def _odd(table: Table, rng: random.Random) -> None:
    """States the reader's plain numbers never reach (a bare pot) come up now and then."""
    for state in table.book.states("odd"):
        now = rng.random() < 0.1
        if state["kind"] == "flag":
            table.run.states[state["id"]] = now
        elif state["kind"] == "choice":
            table.run.states[state["id"]] = rng.choice(state["values"]) if now else None


def _one(upto: list[Sheet], size: int, starts: list[Record], n: int) -> Run:
    """Player `n` through the act made of the last `size` sheets. The seed is all that tells players apart, so order doesn't matter."""
    return walk(upto, n, Run(**json.loads(json.dumps(starts[n % len(starts)]))) if starts else None, upto[-size:])


def _share(upto: list[Sheet], size: int, starts: list[Record], mine: range) -> list[Run]:
    return [_one(upto, size, starts, n) for n in mine]


def _walk_act(upto: list[Sheet], act: list[Sheet], starts: list[Record], runs: int, jobs: int = 1) -> Walked:
    if jobs == 1:
        walked = _share(upto, len(act), starts, range(runs))
    else:
        with ProcessPoolExecutor(jobs, mp_context=get_context("forkserver")) as pool:
            shares = [pool.submit(_share, upto, len(act), starts, range(k, runs, jobs)) for k in range(jobs)]
            by_share = [s.result() for s in shares]
        walked = [by_share[n % jobs][n // jobs] for n in range(runs)]
    ends = [r for r in walked if holds(upto[-1].head["ends"], r)]
    return Walked({x for r in walked for x in r.said}, len(ends), [asdict(r) | {"rules": {}, "whens": {}, "fixed": {}} for r in ends])


def _kept(upto: list[Sheet], act: list[Sheet], starts: list[Record], runs: int, cache: Path, jobs: int) -> Walked:
    """The same walk, from the cache if nothing it depends on has changed."""
    code = "".join(p.read_text(encoding="utf-8") for p in sorted(Path(__file__).parent.glob("sheet_*.py")))
    name = hashlib.sha256(json.dumps([runs, code, [[s.id, s.head, s.records] for s in upto]]).encode()).hexdigest()[:24]
    cache.mkdir(parents=True, exist_ok=True)
    for old in cache.glob("*.json"):
        if time.time() - old.stat().st_mtime > CACHE_DAYS * 86400:
            old.unlink()
    file = cache / f"{name}.json"
    if file.exists():
        kept = json.loads(file.read_text(encoding="utf-8"))
        return Walked(set(kept["said"]), kept["ended"], kept["ends"])
    out = _walk_act(upto, act, starts, runs, jobs)
    part = file.with_suffix(".part")
    part.write_text(json.dumps({"said": sorted(out.said), "ended": out.ended, "ends": out.ends}), encoding="utf-8")
    part.replace(file)
    return out


def coverage(sheets: list[Sheet], runs: int = RUNS, cache: Path | None = None, jobs: int = 1) -> list[str]:
    """Lines many random players never met, and answers nothing in their own stretch reads after the first reply."""
    said, starts, upto, out = set[str](), list[Record](), list[Sheet](), list[str]()
    for act in acts(sheets):
        upto += act
        many = players(act, runs)
        walked = _kept(upto, act, starts, many, cache, jobs) if cache else _walk_act(upto, act, starts, many, jobs)
        said |= walked.said
        starts = walked.ends
        out.append(f"{walked.ended} of {many} random players went from {act[0].id} to the end of {act[-1].id}")
        if not starts:
            out.append(f"nobody reached the end of {act[-1].id}, so nothing after it was walked")
            break
    for sheet in sheets:
        spoken = [x for x in sheet["lines"] if not x["in"].startswith(("card:", "row:", "built:", "goal", "raid"))]
        out += [f"{sheet.id}: nobody ever met line {x['id']} ({x['when']})" for x in spoken if x["id"] not in said]
        read = {(a.name, a.val) for k in ("lines", "scene", "people") for x in sheet[k] for a in conditions.atoms(conditions.parse(x["when"]))}
        for offer in sheet["offers"]:
            unread = [a for a in [*(a["id"] for a in offer["answers"]), *(["left"] if offer["left"] else [])] if (offer["id"], a) not in read]
            out += [f"{sheet.id}: after the reply, nothing here names {offer['id']}={a}" for a in unread]
    return out
