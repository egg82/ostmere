"""The screen is put into Next with no wattle and nobody weaving, and is built once something weaves it: a rule with a condition
goes before Next, and Next before an Otherwise rule (672, 679)."""
import json
from collections.abc import Callable
from dataclasses import replace

import pytest

from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import AmountMark, CardShare, CardState, MixRule, OnStore, Otherwise, QueuedRun, QueuedTap, TapRule
from ashfall_app.economy.stores import amount_in, put
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import SaveMix, SetQueue, SetRules
from ashfall_app.game.api import view, visit
from ashfall_app.game.save import Save, decode, encode
from tests.game.opening.cut_in.test_ready_starts import done, kept
from tests.game.opening.player import catalogue

SCREEN, WEAVE, FORAGE, MIX = CardId("screen_fire"), CardId("weave_wattle"), CardId("forage"), MixId("ww")
WATTLE, STONES, DAMP = StoreId("wattle"), StoreId("stones"), StoreId("damp_wood")
FIRST = 9200
AWAY = 4 * 3600
LOW = TapRule(OnStore(WATTLE, False, AmountMark(units(24)), AmountMark(units(30))), WEAVE)


def bare() -> Save:
    """The screen's last stage is left, with no wattle, stones for it and wood to weave with."""
    save = kept(FIRST)
    now = save.economy.time
    stores = {**save.economy.stores, WATTLE: put(0, now), STONES: put(units(48), now), DAMP: put(units(1000), now)}
    economy = replace(save.economy, stores=stores, cards={**save.economy.cards, SCREEN: CardState(stage=3)})
    return visit(replace(save, economy=economy), catalogue()[0], now, False).save


def later(save: Save, *after: int, opened: bool = False) -> Save:
    start = save.economy.time
    for seconds in after:
        save = visit(save, catalogue()[0], start + seconds, opened).save
    return save


def otherwise() -> Save:
    return done(bare(), SaveMix(MIX, (CardShare(WEAVE, 10_000),), "ww"), SetRules(PLAYER, (MixRule(Otherwise(), MIX),)),
                SetQueue((QueuedTap(SCREEN, 4),)))


def queued() -> Save:
    """The screen into Next with nobody weaving, and behind it a line that can start."""
    return done(bare(), SetQueue((QueuedTap(SCREEN, 4), QueuedRun(FORAGE))))


def test_the_owners_case_a_rule_weaves_while_they_are_away_and_the_screen_is_built() -> None:
    begun = later(queued(), 1)
    assert begun.economy.days[PLAYER].tap == FORAGE and begun.economy.cards[SCREEN].stage == 3
    built = later(done(begun, SetRules(PLAYER, (LOW,))), AWAY)
    assert built.economy.cards[SCREEN].stage == 4 and built.economy.orders.queue == ()


@pytest.mark.parametrize("opened", [False, True])
def test_next_goes_before_an_otherwise_mix_which_goes_on_after_it(opened: bool) -> None:
    built = later(otherwise(), AWAY, opened=opened)
    assert built.economy.cards[SCREEN].stage == 4 and built.economy.orders.queue == ()
    assert amount_in(later(built, 600).economy, WATTLE) > amount_in(built.economy, WATTLE)


def ruled() -> Save:
    return done(later(queued(), 1), SetRules(PLAYER, (LOW,)))


@pytest.mark.parametrize("save", [otherwise, ruled])
def test_one_long_settle_is_many_short_ones(save: Callable[[], Save]) -> None:
    whole, parts = later(save(), AWAY), later(save(), 1, 60, 179, 180, 181, 367, 900, 901, 2000, AWAY)
    assert whole.economy == parts.economy


def test_a_save_with_a_queue_as_it_was_written_before_loads_and_plays_on() -> None:
    document = json.loads(encode(bare()))
    document["economy"]["orders"]["queue"] = [{"is": "queued_tap", "card": "screen_fire", "until": 4},
                                              {"is": "queued_run", "card": "forage", "done": 0}]
    save = decode(json.dumps(document))
    screen, line = view(save, catalogue()[0]).queue.rows
    assert line.lacks == () and [store for store, _, _ in screen.lacks] == [WATTLE]
    played = later(save, AWAY)
    assert played.economy.cards[SCREEN].stage == 4 and played.economy.orders.queue == ()
