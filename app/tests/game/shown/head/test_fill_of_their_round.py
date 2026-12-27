"""854, 864: a bar shows who is at work now. The player's round while their hands are on the job, the others' from empty once they leave it, and
what is left of the player's, standing, when nobody is on it. Each view's bar is where the last one's was going, but at an end and at a tap."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PersonId
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.economy.state import CardShare
from ashfall_app.game.actions import RunMix, SaveMix
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from tests.game.taps.test_tap_a_round import MIX, did, later, made, shown, tap, town, whole

__all__ = ["made", "town", "whole"]

ROOTS = "dig_roots"
"""Somebody who isn't the player has it in her day, all through these."""
ALONE = "cut_poles"
"""Nobody else works it, with Lucy's mix set on wood."""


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


def left(town: Save, made: Catalogue) -> tuple[Save, int]:
    """The player's mix has had the job and no longer has, and where their round of it stands."""
    mixed = later(town, made, 500)
    assert bar(mixed, made)[0] > 0 < bar(mixed, made)[1]
    return mix(mixed, made, "cut_wood", "scavenge"), bar(mixed, made)[0]


@pytest.fixture(scope="module")
def idle(town: Save, made: Catalogue) -> Save:
    return left(town, made)[0]


def test_theirs_runs_from_empty_once_the_hands_leave(idle: Save, made: Catalogue) -> None:
    assert dict(next(s for s in view(idle, made).stores if s.store == "roots").sources)[ROOTS] > 0
    assert bar(idle, made)[0] == 0 < bar(idle, made)[1]
    on = later(idle, made, 100)
    assert bar(on, made)[0] > 0 and follows(idle, on, made)


def test_theirs_stands_the_same_after_one_step_and_after_thirty(idle: Save, made: Catalogue) -> None:
    assert bar(later(idle, made, 3000, 30), made) == bar(later(idle, made, 3000), made)


def test_theirs_goes_on_through_a_tap_on_another_job(idle: Save, made: Catalogue) -> None:
    on = later(idle, made, 100)
    other = tap(on, made, "cut_wood")
    assert follows(on, other, made) and follows(other, later(other, made, 10), made)


def test_a_tap_shows_the_round_and_theirs_is_empty_at_its_end(idle: Save, made: Catalogue) -> None:
    run = tap(later(idle, made, 100), made, ROOTS)
    assert bar(run, made)[0] == 0 < bar(run, made)[1] and follows(run, later(run, made, 10), made)
    ready = shown(run, made, ROOTS).ready_at
    assert ready is not None
    nearly = later(run, made, ready - run.economy.time - 1)
    end = later(nearly, made, 1)
    assert bar(nearly, made)[0] > QUANTITY_SCALE * 9 // 10 and bar(end, made)[0] == 0 < bar(end, made)[1]
    assert follows(end, later(end, made, 60), made)


def test_the_round_stands_only_when_nobody_is_on_it(town: Save, made: Catalogue) -> None:
    wood = SaveMix(MixId("w"), (CardShare(CardId("cut_wood"), 10_000),), "w")
    wooded = did(did(town, made, wood), made, RunMix(PersonId("lucy"), MixId("w")))
    mixed = later(mix(later(wooded, made, 500), made, "cut_wood", "scavenge", ALONE), made, 300)
    stood = bar(mixed, made, ALONE)[0]
    idle = mix(mixed, made, "cut_wood", "scavenge")
    assert stood > 0 and bar(idle, made, ALONE) == bar(later(idle, made, 100), made, ALONE) == (stood, 0)


def test_the_mix_takes_it_up_where_it_left_it(town: Save, made: Catalogue) -> None:
    away, stood = left(town, made)
    back = mix(later(away, made, 100), made, "cut_wood", "scavenge", ROOTS)
    assert bar(back, made)[0] == stood and follows(back, later(back, made, 60), made)


def test_it_stands_empty_with_no_room_for_it(town: Save, made: Catalogue) -> None:
    away = mix(later(town, made, 500), made, "cut_wood", "scavenge")
    roots = StoreId("roots")
    held = {**away.economy.stores, roots: replace(away.economy.stores[roots], start_value=10**6 * QUANTITY_SCALE, rate=0)}
    assert bar(replace(away, economy=replace(away.economy, stores=held)), made) == (0, 0)
