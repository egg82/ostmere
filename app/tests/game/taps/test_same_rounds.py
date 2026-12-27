"""Every round of an everyday job takes the same time and brings the same, the first as the hundredth and by hand as in a mix."""
import json
from dataclasses import replace
from typing import Any

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import CardShare
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE as ONE
from ashfall_app.engine.core.units import RATE_SCALE
from ashfall_app.game.actions import RunMix, SaveMix
from ashfall_app.game.save import Save, decode, encode
from tests.economy.small import HOUR
from tests.game.joined import done_work
from tests.game.taps.test_tap_a_round import JOBS, LATE, LINES, MIX, did, first, later, made, shown, tap, town, whole

__all__ = ["made", "town", "whole"]
LONG = ("walk_snares", "hand_on_stone", *LATE)
"""Each takes an hour of hands or more for one round (867), and nobody else has a part of it."""
EACH = tuple(card for card in LINES if card not in LONG)


@pytest.fixture(scope="module")
def fresh(town: Save) -> Save:
    """Nobody's mix is on, the player's least of all."""
    days = town.economy.days
    return replace(town, economy=replace(town.economy, days={**days, PLAYER: replace(days[PLAYER], active=None)}))


def stocked(save: Save, made: Catalogue, card: str) -> Save:
    """Enough of what one round takes, and none of what it makes."""
    kind, now = made.cards[CardId(card)], save.economy.time
    line = kind.standing
    takes = [s for s, _ in line.takes] if line else [s for case in kind.inputs for s in case.value]
    stores = {s: put(30 * ONE, now) for s in takes} | ({line.makes[0][0]: put(6 * ONE, now)} if line else {})
    return replace(save, economy=replace(save.economy, stores={**save.economy.stores, **stores}))


def a_round(save: Save, made: Catalogue, card: str) -> tuple[Save, int, int, int]:
    """One tap: the save at its end, how long its tile says it is, when that ends, and what it brings that nobody else would have."""
    save = stocked(save, made, card)
    run = tap(save, made, card)
    tile = shown(run, made, card)
    assert tile.ready_at is not None and done_work(tile) in (0, None)
    span = tile.ready_at - save.economy.time
    nearly = later(run, made, span - 1)
    end = later(nearly, made, 1)
    assert end.economy.days[PLAYER].tap is None and nearly.economy.days[PLAYER].tap == card
    return end, tile.work, span, first(end, made, card) - first(later(save, made, span), made, card)


@pytest.mark.parametrize("card", EACH)
def test_the_first_round_is_as_long_as_every_other_and_brings_as_much(fresh: Save, made: Catalogue, card: str) -> None:
    save, got = fresh, list[tuple[int, int, int]]()
    for hundredth in (False, True):
        if hundredth:
            save = replace(save, economy=replace(save.economy, tallies={**save.economy.tallies, f"worked:{card}:times": 99}))
        save, *one = a_round(save, made, card)
        got.append((one[0], one[1], round(one[2] / ONE * 100)))
    assert got == [got[0]] * 2 and got[0][0] == got[0][1] >= 300 and got[0][2] == 100
    mixed = did(did(stocked(fresh, made, card), made, SaveMix(MIX, (CardShare(CardId(card), 10_000),), "m")), made, RunMix(PLAYER, MIX))
    assert shown(mixed, made, card).ready_at == mixed.economy.time + got[0][0]


@pytest.mark.parametrize("card", LONG)
def test_a_round_of_an_hour_or_more_lasts_all_of_it_from_the_first_tap_on(fresh: Save, made: Catalogue, card: str) -> None:
    save = stocked(fresh, made, card)
    run = tap(save, made, card)
    ready, work = shown(run, made, card).ready_at, shown(run, made, card).work
    assert work >= HOUR and ready is not None and ready - save.economy.time == work
    assert later(run, made, work).economy.days[PLAYER].tap is None


def test_a_save_of_the_live_build_with_a_run_under_way_loads_and_the_next_round_is_whole(fresh: Save, made: Catalogue) -> None:
    """The live build tallied a job's first rounds by hand, and a run under way there may be shorter than a whole one."""
    doc: Any = json.loads(encode(tap(stocked(fresh, made, "cook_pot"), made, "cook_pot")))
    run = doc["economy"]["orders"]["queue"][0]
    run["of"] //= 4
    run["done"] = doc["economy"]["tallies"]["worked:cook_pot"] = run["of"] // 3
    doc["economy"]["tallies"]["by_hand:cook_pot"] = 1
    old = decode(json.dumps(doc))
    tile = shown(old, made, "cook_pot")
    assert tile.work == run["of"] // RATE_SCALE and tile.ready_at is not None
    assert abs(tile.ready_at - old.economy.time - (run["of"] - run["done"]) // RATE_SCALE) <= 1
    end = later(old, made, tile.ready_at - old.economy.time)
    assert end.economy.days[PLAYER].tap is None and end.economy.tallies["by_hand:cook_pot"] == 1
    _, work, span, _ = a_round(end, made, "cook_pot")
    assert work == span >= 300 > tile.work


@pytest.mark.parametrize("saved", [False, True], ids=["away", "saved"])
def test_a_save_and_time_away_in_mid_round_change_nothing(fresh: Save, made: Catalogue, saved: bool) -> None:
    run = later(tap(fresh, made, "cook_pot"), made, 7)
    one = later(run, made, 60)
    assert one.economy == (later(decode(encode(run)), made, 60) if saved else later(run, made, 60, 30)).economy


def test_a_round_that_is_left_keeps_what_is_done(fresh: Save, made: Catalogue) -> None:
    """The store of what it takes runs dry, and is filled a minute later."""
    run = later(tap(fresh, made, "cook_pot"), made, 8)
    whole_one = shown(run, made, "cook_pot").work
    roots, now = StoreId("roots"), run.economy.time
    off = replace(run, economy=replace(run.economy, days={**run.economy.days, PLAYER: replace(run.economy.days[PLAYER], tap=None)},
                                       stores={**run.economy.stores, roots: put(0, now)}))
    off = later(off, made, 60)
    assert shown(off, made, "cook_pot").work == whole_one
    on = tap(stocked(off, made, "cook_pot"), made, "cook_pot")
    tile = shown(on, made, "cook_pot")
    assert (tile.work, done_work(tile), tile.ready_at) == (whole_one, 8, on.economy.time + whole_one - 8)
