"""Towns whose player cooks by turns while away, with every reuse of a settled town checked against settling it anew. When this fails, something
new reads an amount: give its marks to `_lines` in economy/settling/alike.py. The real towns are the sheets' own, at a point of the story from
a seed, with a pot and digging of our own in them, since only a card done over and over brings a town round to where it was."""
from collections.abc import Callable
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER, StateId
from ashfall_app.economy.settling.alike import BY_AMOUNT
from ashfall_app.economy.state import Day
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import StoreId
from ashfall_app.game import api
from ashfall_app.game.save import Save
from tests.design.design_sheets import compiled
from tests.game.shown.random_saves import random_save
from tests.game.stops.checked import check_every_reuse
from tests.game.stops.cooking import CHOP, ROOTS, SPAN, Made, at_dusk, crossing_a_mark, learning, mix, over_a_line, pot, running_out, smoking
from tests.game.stops.made_up import made_up

REAL = {2: (120, 12), 28: (120, 12), 14: (180, 12), 19: (120, 12), 108: (120, 12), 31: (240, 12)}
"""Seeds of towns, with how many seconds each goes on and the fewest reuses in them: three of act i, two of act ii, and the opening."""

SEEDS = (1, 7, 17, 48, 63, 108, 172)
"""Of made-up towns. Each goes red for a clause of alike.py that is left out; 108 found a pile that had all it wanted taken for one that hadn't."""


@pytest.fixture(scope="module")
def made() -> Catalogue:
    sheets = compiled()
    return replace(sheets, cards={**sheets.cards, **{c.id: c for c in (pot({"roots": 3}), ROOTS, CHOP)}}, stores=sheets.stores | {StoreId("broth")})


def cooks(made: Catalogue, seed: int) -> Save:
    """Everybody else chops wood, and the stores that are read by their very amount are empty: where one of those moves nothing is reused."""
    save, both, chop = random_save(made, seed, False), mix("both", pot=5000, dig=5000), mix("chop", chop=10_000)
    town = save.economy
    others = {**{p: Day(chop.id) for p in made.people}, **{c.crew: Day(chop.id) for c in made.crews}}
    stores = {**{s: x for s, x in town.stores.items() if s not in BY_AMOUNT}, StoreId("roots"): put(0, town.time)}
    story = replace(save.story, states={**save.story.states, StateId("player_is"): "town"})   # one who is hurt lies in bed, and cooks nothing
    return replace(save, story=story, economy=replace(town, mixes=(both, chop), days={**others, PLAYER: Day(both.id)}, stores=stores))


@pytest.mark.parametrize(("town", "reused"), [(crossing_a_mark, 30), (at_dusk, 30), (over_a_line, 10), (running_out, 10), (learning, 30)])
def test_a_made_up_town_is_reused_only_as_it_would_settle(town: Callable[[], Made], reused: int, monkeypatch: pytest.MonkeyPatch) -> None:
    small, save = town()
    checked = check_every_reuse(monkeypatch)
    api.advance(save, small, SPAN)
    assert checked["town"] >= reused and checked["still"]


@pytest.mark.parametrize(("shared", "fewest", "most"), [(False, 30, 10_000), (True, 0, 0)])
def test_two_stores_are_read_by_their_amounts_only_where_they_share_a_cellar(shared: bool, fewest: int, most: int, monkeypatch: pytest.MonkeyPatch) -> None:
    small, save = smoking(shared)
    checked = check_every_reuse(monkeypatch)
    api.advance(save, small, SPAN)
    assert fewest <= checked["town"] <= most


@pytest.mark.parametrize("seed", REAL)
def test_a_real_town_is_reused_only_as_it_would_settle(made: Catalogue, seed: int, monkeypatch: pytest.MonkeyPatch) -> None:
    save = cooks(made, seed)
    checked = check_every_reuse(monkeypatch)
    api.advance(save, made, save.economy.time + REAL[seed][0])
    assert checked["town"] >= REAL[seed][1] and checked["still"]


@pytest.mark.parametrize("seed", SEEDS)
def test_a_town_from_a_seed_is_reused_only_as_it_would_settle(seed: int, monkeypatch: pytest.MonkeyPatch) -> None:
    small, save = made_up(seed)
    checked = check_every_reuse(monkeypatch)
    api.advance(save, small, save.economy.time + SPAN)
    assert checked["town"] >= 10
