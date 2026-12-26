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


def counting(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """One entry for each time the town is settled from here on."""
    out, settle = list[int](), paying.settle

    def counted(town: Town) -> paying.Billed:
        out.append(town.economy.time)
        return settle(town)
    monkeypatch.setattr(paying, "settle", counted)
    return out


@pytest.fixture
def runs(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    return counting(monkeypatch)


def anew(monkeypatch: pytest.MonkeyPatch) -> None:
    def never(*_: object) -> None:
        return None
    monkeypatch.setattr(Settled, "like", misses)
    monkeypatch.setattr(loop, "unnoticed", never)


@pytest.fixture(scope="module")
def slow(made: Catalogue, cooks: Save) -> tuple[api.Advanced, int]:
    """With every stop settled anew, and how often that settled."""
    with pytest.MonkeyPatch.context() as patch:
        counted = counting(patch)
        anew(patch)
        return api.advance(cooks, made, SPAN), len(counted)


def test_the_same_save_for_fewer_looks(made: Catalogue, cooks: Save, slow: tuple[api.Advanced, int], runs: list[int]) -> None:
    quick = api.advance(cooks, made, SPAN)
    looks, pots, (anewed, times) = len(runs), state_of(quick.save.economy, COOK).stage, slow
    print("looks", looks, "anew", times, "pots", pots)
    assert pots > 10 and times >= pots
    assert (encode(quick.save), quick.finished) == (encode(anewed.save), anewed.finished)
    assert looks <= times - pots // 2, "14 for 23 as this was written"
