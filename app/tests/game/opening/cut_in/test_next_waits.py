"""The screen is put into Next with no wattle and nobody weaving, and is built once something weaves it: a rule with a condition
goes before Next, and Next before an Otherwise rule (672, 679)."""
import json
from collections.abc import Callable
from dataclasses import replace

import pytest

from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import AmountMark, CardShare, CardState, MixRule, OnStore, Otherwise, QueuedMix, QueuedRun, QueuedTap, StoreAt, \
    TapRule
from ashfall_app.economy.stores import amount_in, put
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import RunMix, SaveMix, SetQueue, SetRules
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


OWN, ELSE = MixId("own"), MixId("else")
NEVER = OnStore(WATTLE, True, AmountMark(units(10**6)), AmountMark(units(10**6)))


def mixed(own: CardId, rule: CardId, when: OnStore | Otherwise) -> Save:
    """The queue's mix weaves and forages with wood to weave for a short while, over the player's `own` mix and a `rule`'s."""
    save = bare()
    save = replace(save, economy=replace(save.economy, stores={**save.economy.stores, DAMP: put(units(2), save.economy.time)}))
    return done(save, SaveMix(MIX, (CardShare(WEAVE, 5_000), CardShare(FORAGE, 5_000)), "ww"),
                SaveMix(OWN, (CardShare(own, 10_000),), "own"), SaveMix(ELSE, (CardShare(rule, 10_000),), "else"), RunMix(PLAYER, OWN),
                SetRules(PLAYER, (MixRule(when, ELSE),)), SetQueue((QueuedMix(MIX, StoreAt(WATTLE, units(10**6))),)))


@pytest.mark.parametrize(("own", "rule", "when", "stays"), [
    (WEAVE, FORAGE, Otherwise(), False), (FORAGE, WEAVE, Otherwise(), True), (WEAVE, FORAGE, NEVER, True), (FORAGE, WEAVE, NEVER, False)])
def test_the_queues_mix_leaves_as_a_card_runs_dry_that_what_runs_without_the_queue_lacks(
        own: CardId, rule: CardId, when: OnStore | Otherwise, stays: bool) -> None:
    played = later(mixed(own, rule, when), AWAY).economy
    assert amount_in(played, DAMP) < units(1) and len(played.orders.queue) == stays


def ruled() -> Save:
    return done(later(queued(), 1), SetRules(PLAYER, (LOW,)))


@pytest.fixture
def settled(request: pytest.FixtureRequest) -> tuple[Save, Save]:
    """A save and it settled once over the whole absence, before the test is timed."""
    save: Save = request.param()
    return save, later(save, AWAY)


@pytest.mark.parametrize("settled", [otherwise, ruled], indirect=True)
def test_one_long_settle_is_many_short_ones(settled: tuple[Save, Save]) -> None:
    save, whole = settled
    assert whole.economy == later(save, 1, 60, 179, 180, 181, 367, 900, 901, 2000, AWAY).economy


@pytest.fixture(scope="module")
def written_before() -> Save:
    """A save with a queue as it was written before, loaded."""
    document = json.loads(encode(bare()))
    document["economy"]["orders"]["queue"] = [{"is": "queued_tap", "card": "screen_fire", "until": 4},
                                              {"is": "queued_run", "card": "forage", "done": 0}]
    return decode(json.dumps(document))


def test_a_queue_as_it_was_written_before_says_what_each_row_lacks(written_before: Save) -> None:
    screen, line = view(written_before, catalogue()[0]).queue.rows
    assert line.lacks == () and [store for store, _, _ in screen.lacks] == [WATTLE]


def test_a_save_with_a_queue_as_it_was_written_before_loads_and_plays_on(written_before: Save) -> None:
    played = later(written_before, AWAY)
    assert played.economy.cards[SCREEN].stage == 4 and played.economy.orders.queue == ()
