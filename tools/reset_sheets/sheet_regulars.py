"""Play the whole story as somebody who always comes back after the same gap.

The random players of `sheet_walk` are seldom away twice running, so none of them shows a scene that waits for a visit a
regular never makes.
"""
from __future__ import annotations

import random
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import sheet_walk as walk
from sheet_model import Run, Sheet
from sheet_play import Table
from sheet_words import holds

GAPS = (1, 3, 7, 30)
"""Days between one visit and the next."""
SEEDS = 2
MOST = 150
"""Visits a regular has for a stretch that doesn't give more itself. The slowest seen took 33."""
LAZY = 0.1


def stops(sheets: list[Sheet], gap: int, seed: int) -> str | None:
    """The stretch whose end a regular never reaches, or None if they reach them all. Later stretches of an act open without it, so a thread left hanging shows here too."""
    rng, run = random.Random(f"regular {gap} {seed}"), Run()
    for act in walk.acts(sheets):
        upto = sheets[:sheets.index(act[-1]) + 1]
        table, order = Table(upto, run), [c["id"] for s in upto for c in s["play"]]
        for sheet in act:
            for _ in range(max(MOST, sheet.head.get("visits", 0))):
                if holds(sheet.head["ends"], run):
                    break
                walk.one_visit(table, rng, LAZY, order, gap)
            if not holds(sheet.head["ends"], run):
                return sheet.id
    return None


def report(sheets: list[Sheet], jobs: int) -> list[str]:
    who = [(gap, seed) for gap in GAPS for seed in range(SEEDS)]
    with ProcessPoolExecutor(jobs, mp_context=get_context("forkserver")) as pool:
        ends = [pool.submit(stops, sheets, gap, seed) for gap, seed in who]
        return [f"somebody who looks in every {gap} day(s) " + (f"never sees the end of {e.result()}" if e.result() else f"reaches the end of {sheets[-1].id}")
                for (gap, _), e in zip(who, ends, strict=True)]
