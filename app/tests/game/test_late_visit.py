"""A whole visit on the late save with a compiled catalogue's ids in it."""
from collections.abc import Mapping
from dataclasses import fields, replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.settling import tables
from ashfall_app.economy.shares import Held, Table, Use, Worker
from ashfall_app.economy.state import Day, Mix
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.game import api
from ashfall_app.game.actions import Refusal, SaveMix
from ashfall_app.game.calendar import Asks
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.visits import LookedIn, visit
from tests.game.late_save import Ids, late_save
from tests.game.test_start_share import BEFORE
from tests.story.conftest import made

__all__ = ["made"]


def test_the_late_save_names_real_things_at_the_made_up_counts(made: Catalogue) -> None:
    ids, most = Ids.of(made), Ids()
    assert {f.name: len(getattr(ids, f.name)) for f in fields(Ids)} == {
        f.name: len(getattr(most, f.name)) for f in fields(Ids)} | {"stretches": len(made.stretches)}
    of = {"people": made.people, "cards": made.cards, "stores": made.stores, "open": made.questions, "answered": made.questions,
          "seen": made.beats, "stretches": {s.id for s in made.stretches}}
    assert {name: set(getattr(ids, name)) - set(known) for name, known in of.items()} == {name: set() for name in of}


@pytest.fixture(scope="module")
def late(made: Catalogue) -> Save:
    return late_save(Ids.of(made))


@pytest.fixture(scope="module")
def visited(made: Catalogue, late: Save) -> LookedIn:
    return visit(late, made, late.calendar.last_seen + 60, Asks.OPENS, Seam())


def test_a_whole_visit_runs_on_the_late_save(late: Save, visited: LookedIn) -> None:
    save, got = late, visited
    assert got.began and got.results[0].finish == save.story.owed[0]
    assert all(r.finish.at == save.economy.time for r in got.results[1:]), "only what finishes as the light comes joins it"
    assert got.save.story.owed == ()


@pytest.fixture(scope="module")
def mixing(made: Catalogue, late: Save) -> Save:
    """The late town, visited, with one mix that has jobs."""
    save = api.visit(late, made, late.calendar.last_seen, False).save
    economy = replace(save.economy, mixes=(Mix(MixId("main"), "Main", BEFORE),), days={PLAYER: Day(MixId("main"))})
    return replace(save, economy=replace(economy, orders=replace(economy.orders, queue=())))


def test_a_mix_saved_in_the_late_town_works_each_rate_table_out_once(made: Catalogue, mixing: Save, monkeypatch: pytest.MonkeyPatch) -> None:
    """The town as it is and as it was before the unread scenes are asked after in turns, so the tables of both have to stay."""
    worked, real = list[tables.Asked](), tables.table

    def noting(uses: tuple[Use, ...], workers: tuple[Worker, ...], held: Mapping[StoreId, Held], places: Mapping[CardId, Fraction]) -> Table:
        worked.append((uses, workers, held, places))
        return real(uses, workers, held, places)

    monkeypatch.setattr(tables, "table", noting)
    monkeypatch.setattr(tables, "_last", ())
    got = api.act(mixing, made, mixing.economy.time, SaveMix(MixId("main"), BEFORE[:2], None), mixing.actions)
    assert not isinstance(got, Refusal)
    different = [asked for i, asked in enumerate(worked) if asked not in worked[:i]]
    assert worked and len(worked) == len(different), f"{len(worked)} worked out, {len(different)} of them different"
