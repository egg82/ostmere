"""`begun:` of a job holds from the stage under way on, as format.md and the engine have it."""
from __future__ import annotations

import copy

import sheet_conditions as conditions
from sheet_model import Run, load, played
from sheet_play import Table
from sheets import ROOT

SHEET = played(load(ROOT, "i-1"))[0]
JOB = "clay_hearth"
BEGUN = conditions.parse(f"begun:{JOB}")


def test_a_stage_under_way_is_begun_until_the_job_is_reopened() -> None:
    sheet = copy.deepcopy(SHEET)
    next(c for c in sheet["play"] if c["id"] == JOB).update(when="always")
    run = Run()
    table = Table([sheet], run)
    assert not BEGUN.holds(run)
    table.work([JOB], 1.0)
    assert not run.stages.get(JOB) and BEGUN.holds(run)
    table.scene(dict(sheet["beats"][0]) | {"reopens": [{"when": "always", "card": JOB}]})
    assert not BEGUN.holds(run)
