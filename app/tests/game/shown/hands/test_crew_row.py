"""A crew of several has its row on Town from the moment it has a line or a job, and its day lists what it works (818, SC41)."""

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import CrewId
from ashfall_app.economy.hands.people import Folk
from ashfall_app.game.api import view
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.work import DayKind
from tests.game.shown.random_saves import random_save
from tests.story.conftest import made

__all__ = ["made"]


def test_every_worded_crew_that_works_in_the_sheets_has_a_row(made: Catalogue) -> None:
    words = {s.id for s in made.screens}
    seen = 0
    for seed in (0, 6, 10):
        save = random_save(made, seed, unread=False)
        seam = Seam()
        folk = Folk(seam.town(save.economy, made, facts_of(save, made, seam)))
        works = {crew for crew in folk.crew_of.values()
                 if crew not in folk.sole and folk.for_crew.get(crew) and f"crew:{crew}" in words}
        rows = {CrewId(d.who): d for d in view(save, made).days if d.kind is DayKind.CREW}
        assert works <= set(rows), seed
        for crew in works:
            row, seen = rows[crew], seen + 1
            assert sum(n for _, n in row.job_parts) <= 10_000 and all(n > 0 and n % 100 == 0 for _, n in row.job_parts)
            assert row.job is not None or row.running is not None or row.job_parts, (seed, crew)
            assert crew not in save.economy.days
    assert seen > 0
