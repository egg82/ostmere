"""863: a full store refuses the tap of an everyday job, unless what the round makes goes into a build that has started."""
from dataclasses import replace

import pytest

from ashfall_app.design.cards import ByCrew
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.ids import OPENING, PLAYER
from ashfall_app.economy.stages import players_start
from ashfall_app.economy.state import CardShare, CardState, QueuedRun
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE as ONE
from ashfall_app.game.actions import SetQueue, Why
from ashfall_app.game.api import Done, act
from ashfall_app.game.save import Save, decode, encode
from tests.game.taps.test_tap_a_round import MIX, later, made, shown, tap, town, whole

__all__ = ["made", "town", "whole"]
JOB, STONES, FULL = "scavenge", StoreId("stones"), 10**6 * ONE


@pytest.fixture(scope="module")
def build(made: Catalogue) -> CardId:
    return next(c.id for c in made.cards.values() if players_start(c) and c.stretch != OPENING and isinstance(c.doer, ByCrew)
                and any(case.value.get(STONES) for case in c.inputs))


def full(town: Save, made: Catalogue, build: CardId, opens: bool) -> tuple[Save, Catalogue]:
    """With no build that wants stones but this one, if it is open."""
    never = {c.id: replace(c, stages=0) for c in made.cards.values() if c.stages and any(case.value.get(STONES) for case in c.inputs)}
    cards = {**made.cards, **never, build: replace(made.cards[build], when=ALWAYS, needs={})} if opens else {**made.cards, **never}
    return replace(town, economy=replace(town.economy, stores={**town.economy.stores, STONES: put(FULL, town.economy.time)})), replace(made, cards=cards)


def refused(save: Save, made: Catalogue) -> bool:
    got, tile = act(save, made, save.economy.time, SetQueue((QueuedRun(CardId(JOB)),), True), save.actions), shown(save, made, JOB)
    said = not isinstance(got, Done)
    assert tile.no_room is said and (tile.lacks is not None) is said and (not said or tile.laid_for is None and got == tile.lacks and got.why is Why.GREYED)
    return said


@pytest.mark.parametrize("opens", [False, True], ids=["none", "open"])
def test_a_full_store_refuses_with_no_build_started(town: Save, made: Catalogue, build: CardId, opens: bool) -> None:
    save, there = full(town, made, build, opens)
    assert refused(save, there)


@pytest.mark.parametrize("by", ["tap", "share"])
def test_a_started_build_gets_the_piece(town: Save, made: Catalogue, build: CardId, by: str) -> None:
    save, there = full(town, made, build, True)
    if by == "tap":
        save = replace(save, economy=replace(save.economy, cards={**save.economy.cards, build: CardState(tapped=True)}))
    else:
        mixes = tuple(replace(mix, parts=(CardShare(build, 3333),)) if mix.id == MIX else mix for mix in save.economy.mixes)
        save = replace(save, economy=replace(save.economy, mixes=mixes))
    save = later(save, there, 1)
    pile = save.economy.cards.get(build, CardState()).pile.get(STONES, 0)
    assert not refused(save, there) and shown(save, there, JOB).laid_for == build
    run = decode(encode(later(tap(save, there, JOB), there, 5)))
    assert shown(run, there, JOB).laid_for == build and not shown(run, there, JOB).no_room
    ends = shown(run, there, JOB).ready_at
    assert ends is not None
    end = later(run, there, ends - run.economy.time)
    assert end.economy.cards[build].pile.get(STONES, 0) - pile >= ONE


def test_the_hands_let_go_as_the_store_fills_and_keep_what_is_done(town: Save, made: Catalogue, build: CardId) -> None:
    save, there = full(town, made, build, False)
    run = later(tap(replace(save, economy=town.economy), there, JOB), there, 5)
    filled = later(replace(run, economy=replace(run.economy, stores={**run.economy.stores, STONES: put(FULL, run.economy.time)})), there, 1)
    entry = filled.economy.orders.queue[0]
    assert filled.economy.days[PLAYER].tap is None and isinstance(entry, QueuedRun) and entry.done > 0


@pytest.mark.parametrize("opens", [False, True], ids=["none", "open"])
def test_the_mixs_bar_on_a_full_store_fills_only_while_a_pile_gets_the_pieces(town: Save, made: Catalogue, build: CardId, opens: bool) -> None:
    """A build that is open and not started gets them too, though the tile says full and a tap is refused."""
    save, there = full(town, made, build, opens)
    on = later(save, there, 180)
    tile, pile = shown(on, there, JOB), on.economy.cards.get(build, CardState()).pile.get(STONES, 0)
    assert tile.no_room and tile.laid_for is None
    assert (pile > 0, tile.fill is not None) == (opens, opens)
