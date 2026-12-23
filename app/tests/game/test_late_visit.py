"""A whole visit on the late save with a compiled catalogue's ids in it."""
from dataclasses import fields

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.game.calendar import Asks
from ashfall_app.game.known import Seam
from ashfall_app.game.visits import visit
from tests.game.late_save import Ids, late_save
from tests.story.conftest import made

__all__ = ["made"]


def test_the_late_save_names_real_things_at_the_made_up_counts(made: Catalogue) -> None:
    ids, most = Ids.of(made), Ids()
    assert {f.name: len(getattr(ids, f.name)) for f in fields(Ids)} == {
        f.name: len(getattr(most, f.name)) for f in fields(Ids)} | {"stretches": len(made.stretches)}
    of = {"people": made.people, "cards": made.cards, "stores": made.stores, "open": made.questions, "answered": made.questions,
          "seen": made.beats, "stretches": {s.id for s in made.stretches}}
    assert {name: set(getattr(ids, name)) - set(known) for name, known in of.items()} == {name: set() for name in of}


def test_a_whole_visit_runs_on_the_late_save(made: Catalogue) -> None:
    save = late_save(Ids.of(made))
    got = visit(save, made, save.calendar.last_seen + 60, Asks.OPENS, Seam())
    assert got.began and got.results[0].finish == save.story.owed[0]
    assert all(r.finish.at == save.economy.time for r in got.results[1:]), "only what finishes as the light comes joins it"
    assert got.save.story.owed == ()
