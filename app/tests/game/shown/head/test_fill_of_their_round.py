"""854: the bar of a job that others work too is the player's own round of it, and nothing else, so it goes on from view to view."""
from dataclasses import replace

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.economy.state import CardShare
from ashfall_app.game.actions import SaveMix
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from tests.game.taps.test_tap_a_round import MIX, did, later, made, shown, tap, town, whole

__all__ = ["made", "town", "whole"]

ROOTS = "dig_roots"
"""Somebody who isn't the player has it in her day, all through these."""


def bar(save: Save, made: Catalogue, card: str = ROOTS) -> tuple[int, int]:
    """Where the tile's bar stands and how fast it goes. An empty one stands at nothing."""
    fill = shown(save, made, card).fill
    return (fill.start_value, fill.rate) if fill else (0, 0)


def follows(one: Save, two: Save, made: Catalogue) -> bool:
    """The later view's bar is where the earlier one's was going."""
    (start, rate), then = bar(one, made), bar(two, made)[0]
    return abs(start + rate * (two.economy.time - one.economy.time) - then) <= QUANTITY_SCALE // 100


def mix(save: Save, made: Catalogue, *cards: str) -> Save:
    return did(save, made, SaveMix(MIX, tuple(CardShare(CardId(c), 3333) for c in cards), "m"))


def test_a_tap_and_its_end_move_no_bar_but_the_round(town: Save, made: Catalogue) -> None:
    idle = later(mix(later(town, made, 500), made, "cut_wood", "scavenge"), made, 100)
    assert dict(next(s for s in view(idle, made).stores if s.store == "roots").sources)[ROOTS] > 0
    stands = bar(idle, made)[0]
    assert bar(idle, made) == (stands, 0) and stands > 0
    run = tap(idle, made, ROOTS)
    assert bar(run, made)[0] == 0 < bar(run, made)[1] and follows(run, later(run, made, 10), made)
    ready = shown(run, made, ROOTS).ready_at
    assert ready is not None
    nearly = later(run, made, ready - run.economy.time - 1)
    end = later(nearly, made, 1)
    assert bar(nearly, made)[0] > QUANTITY_SCALE * 9 // 10 and bar(end, made) == bar(later(end, made, 60), made) == (stands, 0)


def test_the_mix_takes_it_up_where_it_left_it(town: Save, made: Catalogue) -> None:
    mixed = later(town, made, 500)
    stands = bar(mixed, made)[0]
    assert stands > 0
    away = mix(mixed, made, "cut_wood", "scavenge")
    assert bar(away, made) == bar(later(away, made, 100), made) == (stands, 0)
    back = mix(later(away, made, 100), made, "cut_wood", "scavenge", ROOTS)
    assert bar(back, made)[0] == stands and follows(back, later(back, made, 60), made)


def test_it_stands_while_a_tap_has_the_hands_elsewhere(town: Save, made: Catalogue) -> None:
    mixed = later(town, made, 500)
    other = tap(mixed, made, "cut_wood")
    assert bar(other, made) == (bar(mixed, made)[0], 0)
    ready = shown(other, made, "cut_wood").ready_at
    assert ready is not None
    after = later(other, made, ready - other.economy.time)
    assert bar(after, made)[0] == bar(mixed, made)[0] and follows(after, later(after, made, 60), made)


def test_it_stands_empty_with_no_room_for_it(town: Save, made: Catalogue) -> None:
    away = mix(later(town, made, 500), made, "cut_wood", "scavenge")
    roots = StoreId("roots")
    held = {**away.economy.stores, roots: replace(away.economy.stores[roots], start_value=10**6 * QUANTITY_SCALE, rate=0)}
    assert bar(replace(away, economy=replace(away.economy, stores=held)), made) == (0, 0)
