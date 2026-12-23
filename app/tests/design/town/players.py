"""Players of the sheets' own reader (tools/reset_sheets), with what the game knows read at each of their visits."""
from collections.abc import Collection, Iterator
from random import Random

from sheet_model import Run, Sheet
from sheet_play import Table
from sheet_walk import one_visit

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.ids import PersonId
from ashfall_app.engine.core.ids import CardId
from tests.story.reader_visits import LONG_AGO, lived

VISITS = 3


class _OfRun:
    """The reader's run as the game's `Source`."""

    def __init__(self, run: Run, opened: Collection[str]) -> None:
        self.run, self.opened = run, opened
        self.kept: dict[str, Value] = {k: v for k, v in run.kept.items() if not isinstance(v, list)}

    def value(self, name: Name) -> Value | frozenset[str]:
        if name[0] is Fact.OPENED:
            return name[1] in self.opened
        if name[0] is Fact.DROPPED:   # the reader drops no scenes
            return False
        got = self.run.value(name[0].value, name[1])
        return frozenset(got) if isinstance(got, list) else got

    def busy(self, person: PersonId) -> CardId | None:
        return next((CardId(card) for card, party in self.run.sent.items() if person in party), None)


def visits(made: Catalogue, upto: list[Sheet]) -> Iterator[KeptFacts]:
    """The first visits of the last stretch, by somebody who does every job. The facts are good until the next one."""
    run = Run(day=LONG_AGO - 0.5, visited=list(range(LONG_AGO)))
    run.at["start"] = (0, 0)
    table, rng = Table(upto, run), Random(f"0 {upto[-1].id}")
    for sheet in upto[:-1]:
        lived(run, sheet, [])
    order = [c["id"] for s in upto for c in s["play"]]
    opened = {s.id for s in upto}
    for _ in range(VISITS):
        one_visit(table, rng, 0.0, order, 0)
        yield KeptFacts(made.rules, made.whens, _OfRun(run, opened))
