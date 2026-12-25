"""A town left for hours whose hands gather and cook by turns: the same save as with every stop settled anew and every pot handed over by itself,
for a few looks of the story. Counted, since a busy host can't change that number."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy import loop
from ashfall_app.economy.bill import paying
from ashfall_app.economy.cards import state_of
from ashfall_app.economy.settling.alike import Settled
from ashfall_app.economy.state import CardShare, Day, Mix
from ashfall_app.economy.stores import Town
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.game import api
from ashfall_app.game.save import Save, encode
from tests.design.design_sheets import compiled
from tests.game.stops.cooking import misses

HOUR = 3600
SPAN = 360
COOK, FORAGE = CardId("cook_roots"), CardId("forage")


@pytest.fixture(scope="module")
def made() -> Catalogue:
    sheets = compiled()
    return replace(sheets, cards={**sheets.cards, **{c: replace(sheets.cards[c], when=ALWAYS, needs={}) for c in (COOK, FORAGE)}})


@pytest.fixture(scope="module")
def cooks(made: Catalogue) -> Save:
    save = api.advance(api.new_save(made, 1, 20 * HOUR), made, 60).save
    mix = Mix(MixId("m"), "m", (CardShare(COOK, 5000), CardShare(FORAGE, 5000)))
    return replace(save, economy=replace(save.economy, mixes=(mix,), days={**save.economy.days, PLAYER: Day(mix.id, ())}))


@pytest.fixture
def runs(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    out, settle = list[int](), paying.settle

    def counted(town: Town) -> paying.Billed:
        out.append(town.economy.time)
        return settle(town)
    monkeypatch.setattr(paying, "settle", counted)
    return out


def anew(monkeypatch: pytest.MonkeyPatch) -> None:
    def never(*_: object) -> None:
        return None
    monkeypatch.setattr(Settled, "like", misses)
    monkeypatch.setattr(loop, "unnoticed", never)


def test_the_same_save_for_fewer_looks(made: Catalogue, cooks: Save, runs: list[int], monkeypatch: pytest.MonkeyPatch) -> None:
    quick = api.advance(cooks, made, SPAN)
    looks, pots = len(runs), state_of(quick.save.economy, COOK).stage
    runs.clear()
    anew(monkeypatch)
    slow = api.advance(cooks, made, SPAN)
    print("looks", looks, "anew", len(runs), "pots", pots)
    assert pots > 10 and len(runs) >= pots
    assert (encode(quick.save), quick.finished) == (encode(slow.save), slow.finished)
    assert looks <= len(runs) - pots // 2, "14 for 23 as this was written"
