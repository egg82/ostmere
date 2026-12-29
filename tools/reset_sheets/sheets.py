#!/usr/bin/env python3
"""Check the build sheets, or play them as a story.

    sheets.py check                    what is wrong, then what many random players never met
    sheets.py sums                     only what is wrong with the sums behind the lines' blanks, in seconds
    sheets.py play SAVE [options]      one visit, half a day after the last; SAVE is made if it isn't there
        --do card,card                 what the camp works on, most wanted first (default: everything, as listed)
        --answer o_stay=room           answer a question, or change an answer that can still be changed
        --send card=davy,nest          who goes on a job
        --away 3                       come back after this many days instead
        --visits 3   --upto i-2        play several visits; stop the story at a stretch
"""
from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

import sheet_bill as bill
import sheet_check as check
import sheet_fields as fields
import sheet_regulars as regulars
import sheet_walk as walk
from sheet_model import ROOT, Run, Sheet, load, played
from sheet_play import Table
from sheet_words import holds
from sums.check import blanks


def play(sheets: list[Sheet], a: argparse.Namespace) -> None:
    run = Run(**json.loads(a.save.read_text(encoding="utf-8"))) if a.save.exists() else Run()
    for n in range(a.visits):
        table = Table(sheets, run)
        if n == 0:
            for pair in a.answer:
                table.answer(*pair.split("=", 1))
            for pair in a.send:
                card, _, people = pair.partition("=")
                table.send(card, people.split(","))
        text = table.visit([c for c in a.do.split(",") if c] or [c["id"] for c in table.every("play")], a.away if n == 0 else 0)
        print(f"=== day {int(run.day) + 1}, {'morning' if table.morning() else 'evening'} ===\n{text}")
        if holds(sheets[-1].head["ends"], run):
            print("\n(The end of what is written so far.)")
            break
    a.save.write_text(json.dumps(asdict(run)), encoding="utf-8")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=("check", "sums", "play"))
    p.add_argument("save", nargs="?", type=Path)
    p.add_argument("--root", type=Path, default=ROOT)
    p.add_argument("--upto")
    p.add_argument("--answer", action="append", default=[])
    p.add_argument("--send", action="append", default=[])
    p.add_argument("--do", default="")
    p.add_argument("--away", type=int, default=0)
    p.add_argument("--visits", type=int, default=1)
    a = p.parse_args()
    sheets = load(a.root, a.upto)
    if a.what == "play":
        if a.save is None:
            p.error("play needs a save file")
        play(played(sheets), a)
        return 0
    if a.what == "sums":
        wrong, needed = check.sum_problems(sheets, a.root), blanks(sheets)
        print("\n".join(wrong) or f"every blank has a sum: {len(needed)} forms, {sum(map(len, needed.values()))} blanks")
        return 1 if wrong else 0
    wrong = check.problems(sheets, a.root) + fields.problems(sheets, a.root) + bill.problems(sheets, a.root)
    print("\n".join(wrong) or f"nothing wrong in {len(sheets)} sheet(s), {sum(len(s['lines']) for s in sheets)} lines")
    if not wrong:
        print("\n".join(regulars.report(played(sheets), walk.JOBS)), flush=True)
        print("\n".join(walk.coverage(played(sheets), cache=walk.CACHE, jobs=walk.JOBS)))
    return 1 if wrong else 0


if __name__ == "__main__":
    raise SystemExit(main())
