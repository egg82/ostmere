"""A crew of several has its row on Town from the moment it has a line or a job, and its day lists what it works (818, SC41)."""
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import CrewId
from ashfall_app.economy.hands.people import Folk
from ashfall_app.economy.state import CardState, Segment
from ashfall_app.game.api import view
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from tests.game.shown.hands.test_crews_job_shown import QUARRY, WALLS, crewed, day
from tests.game.shown.random_saves import random_save
from tests.game.shown.test_people_listed import ANN, BOB, HEARTH, begun, met
from tests.story.conftest import made

__all__ = ["made"]


def test_a_crew_nobody_has_set_anything_for_has_a_row_with_its_lines() -> None:
    catalogue = crewed(None, beside=True)
    save = met(begun(catalogue), ANN, BOB)
    [row] = [d for d in view(save, catalogue).days if d.who == HEARTH]
    assert (row.job, row.job_parts, row.active) == (None, ((QUARRY.id, 10_000),), None)
    assert HEARTH not in save.economy.days


def test_a_crews_job_is_on_its_row_beside_its_lines() -> None:
    catalogue = crewed(None, beside=True)
    save = met(begun(catalogue), ANN, BOB)
    save = replace(save, economy=replace(save.economy, cards={**save.economy.cards, WALLS.id: CardState(work=Segment(0, 0, 0))}))
    [row] = [d for d in view(save, catalogue).days if d.who == HEARTH]
    assert row.job_parts == ((WALLS.id, 5_000), (QUARRY.id, 5_000))


def test_the_part_of_a_job_that_has_them_is_sent_only_beside_claims() -> None:
    assert day(None, CardState(work=Segment(0, 0, 0))).job_has is None


def test_every_worded_crew_that_works_in_the_sheets_has_a_row(made: Catalogue) -> None:
    words = {s.id for s in made.screens}
    seen = 0
    for seed in (0, 6, 10):
        save = random_save(made, seed, unread=False)
        seam = Seam()
        folk = Folk(seam.town(save.economy, made, facts_of(save, made, seam)))
        works = {crew for crew in folk.crew_of.values()
                 if crew not in folk.sole and folk.for_crew.get(crew) and f"crew:{crew}" in words}
        rows = {CrewId(d.who): d for d in view(save, made).days if d.crew}
        assert works <= set(rows), seed
        for crew in works:
            row, seen = rows[crew], seen + 1
            assert sum(n for _, n in row.job_parts) <= 10_000 and all(n > 0 and n % 100 == 0 for _, n in row.job_parts)
            assert row.job is not None or row.running is not None or row.job_parts, (seed, crew)
            assert crew not in save.economy.days
    assert seen > 0
