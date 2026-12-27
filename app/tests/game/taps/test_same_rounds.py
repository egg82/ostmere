"""Every round of an everyday job takes the same time and brings the same, the first as the hundredth and by hand as in a mix.
A save from when the first four were short has one under way run out as it was."""
import json
from dataclasses import replace
from fractions import Fraction
from typing import Any

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER, EffectId, PersonId
from ashfall_app.economy.hands.claims import on_owed
from ashfall_app.economy.hands.line_runs import quickened
from ashfall_app.economy.settling.balance import table
from ashfall_app.economy.shares import Part, Use, Worker
from ashfall_app.economy.state import CardShare
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE as ONE
from ashfall_app.game.actions import RunMix, SaveMix, SetQueue
from ashfall_app.game.save import Save, decode, encode
from tests.economy.small import HOUR
from tests.game.joined import done_work
from tests.game.taps.test_tap_a_round import JOBS, LATE, LINES, MIX, did, first, later, made, shown, tap, town, whole

__all__ = ["made", "town", "whole"]
LONG = ("walk_snares", *JOBS, *LATE)
"""Each takes an hour of hands or more for one round (867)."""
EACH = tuple(card for card in LINES if card not in LONG)
OLD = (("cook_pot", 0, 20), ("dig_roots", 1, 45), ("cut_wood", 2, 90))
"""A line, how many short rounds of it an old save had done, and the seconds of the one it was in."""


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
    assert not [name for name in save.economy.tallies if name.startswith("by_hand:")]
    mixed = did(did(stocked(fresh, made, card), made, SaveMix(MIX, (CardShare(CardId(card), 10_000),), "m")), made, RunMix(PLAYER, MIX))
    assert shown(mixed, made, card).ready_at == mixed.economy.time + got[0][0]


@pytest.mark.parametrize("card", LONG)
def test_a_round_of_an_hour_or_more_lasts_all_of_it_from_the_first_tap_on(fresh: Save, made: Catalogue, card: str) -> None:
    save = stocked(fresh, made, card)
    run = tap(save, made, card)
    ready, work = shown(run, made, card).ready_at, shown(run, made, card).work
    assert work >= HOUR and ready is not None and ready - save.economy.time == work
    assert later(run, made, work).economy.days[PLAYER].tap is None


def as_old(save: Save, made: Catalogue, card: str, done: int, seconds: int) -> Save:
    """The save that the build with short rounds wrote 7 seconds into one: its run's length is a whole one's, what is done of it went
    by so many times as fast, and it counted the short ones that were over."""
    doc: Any = json.loads(encode(tap(stocked(save, made, card), made, card)))
    economy = doc["economy"]
    del economy["short_rounds"]
    run = economy["orders"]["queue"][0]
    run["done"] = economy["tallies"][f"worked:{card}"] = -(-run["of"] * 7 // seconds)
    if done:
        economy["tallies"][f"by_hand:{card}"] = done
    return decode(json.dumps(doc))


@pytest.mark.parametrize(("card", "done", "seconds"), OLD)
def test_a_short_round_under_way_in_an_old_save_runs_out_and_the_next_is_whole(fresh: Save, made: Catalogue, card: str, done: int,
                                                                               seconds: int) -> None:
    old = as_old(fresh, made, card, done, seconds)
    assert not [name for name in old.economy.tallies if name.startswith("by_hand:")]
    tile = shown(old, made, card)
    assert (tile.work, tile.ready_at) == (seconds, old.economy.time + seconds - 7)
    end = later(old, made, seconds - 7)
    assert end.economy.days[PLAYER].tap is None and not end.economy.short_rounds
    assert abs(first(end, made, card) - first(later(stocked(fresh, made, card), made, seconds - 7), made, card) - ONE * (seconds - 7) // seconds) <= ONE // 100
    _, work, span, _ = a_round(end, made, card)
    assert work == span >= 300


def test_an_old_short_round_that_is_given_up_leaves_the_next_whole(fresh: Save, made: Catalogue) -> None:
    old = as_old(fresh, made, "cook_pot", 0, 20)
    """The store of what it takes runs dry, the hands leave it, and the player takes it off the list."""
    now = old.economy.time
    dry = replace(old, economy=replace(old.economy, stores={**old.economy.stores, StoreId("roots"): put(0, now)}))
    dropped = did(later(dry, made, 60), made, SetQueue(()))
    assert "cook_pot" not in [getattr(entry, "card", None) for entry in dropped.economy.orders.queue]
    _, work, span, _ = a_round(dropped, made, "cook_pot")
    assert work == span >= 300


@pytest.mark.parametrize("saved", [False, True], ids=["away", "saved"])
def test_a_save_and_time_away_in_mid_round_change_nothing(fresh: Save, made: Catalogue, saved: bool) -> None:
    """The first round that a town ever has reads as no old one."""
    run = later(tap(fresh, made, "cook_pot"), made, 7)
    one = later(run, made, 60)
    assert one.economy == (later(decode(encode(run)), made, 60) if saved else later(run, made, 60, 30)).economy
    assert not one.economy.short_rounds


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


def test_hours_owed_and_a_claim_on_another_card_go_no_faster() -> None:
    """A quarter of the day is a claim's, on another card, and a quarter goes to hours owed."""
    tapped, other = CardId("a"), CardId("b")
    parts = (Part(EffectId("on_b"), Fraction(1, 4), other), Part(EffectId("owed"), Fraction(1, 4), None, 0))
    player = Worker(((PLAYER, Fraction(1)),), ({other: Fraction(1, 4), tapped: Fraction(1, 2)},), parts)
    helper = replace(player, people=((PersonId("x"), Fraction(1)),))
    both = replace(player, people=(*player.people, *helper.people))
    now = quickened((both,), tapped, Fraction(30))
    hands = table((Use(tapped, worked=True), Use(other, worked=True)), now, {})
    assert hands.each[PLAYER] == {tapped: 15, other: Fraction(1, 4)} and hands.each[PersonId("x")] == {tapped: Fraction(1, 2), other: Fraction(1, 4)}
    assert on_owed(now) == on_owed((both,)) == {0: Fraction(1, 2)}
