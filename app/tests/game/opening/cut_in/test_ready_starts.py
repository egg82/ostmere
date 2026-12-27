"""What the page draws as ready starts when it is tapped at that same instant, and is never put in Next in place of a start. What waits for
the hands alone goes into Next (SC75), and what waits for anything else is refused (SC23). Every line and every job that asks nothing first, over the opening's kept saves and states made of them."""
import json
from collections.abc import Callable
from dataclasses import replace
from functools import cache

import pytest

from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.state import AmountMark, CardShare, CardState, Day, MixRule, OnStore, Otherwise, QueuedMix, QueuedRun, StoreAt, TapRule
from ashfall_app.economy.hands.days import in_next
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import Action, RunMix, SaveMix, Send, SetQueue, SetRules, Why
from ashfall_app.game.api import Done, act, view, visit
from ashfall_app.game.save import Save, decode
from ashfall_app.game.views.choices import CardView
from ashfall_app.game.work import CardTap, Queueing
from tests.game.opening.late.stretches import FILE
from tests.game.opening.player import catalogue

LINE, OTHER, SHORT, REST, MIX = CardId("woodcutting"), CardId("forage"), CardId("weave_wattle"), CardId("rest"), MixId("ww")
KEPT = (9200, 14480, 14900, 19450)
LOW = OnStore(StoreId("dry_wood"), False, AmountMark(units(10**6)), AmountMark(units(2 * 10**6)))
"""It holds whatever there is."""
type Make = Callable[[Save], Save]


def done(save: Save, *actions: Action) -> Save:
    for action in actions:
        got = act(save, catalogue()[0], save.economy.time, action, save.actions)
        assert isinstance(got, Done), got
        save = got.save
    return save


@cache
def kept(at: int) -> Save:
    """That save with no rule and nothing in Next."""
    (row,) = (r for r in map(json.loads, FILE.read_text(encoding="utf-8").splitlines()) if r["at"] == at)
    return done(decode(json.dumps(row["save"])), SetRules(PLAYER, ()), SetQueue(()))


def holding(n: int) -> Make:
    def made(save: Save) -> Save:
        now = save.economy.time
        stores = {store: put(units(n), now) for store in save.economy.stores}
        return visit(replace(save, economy=replace(save.economy, stores=stores)), catalogue()[0], now, False).save
    return made


def after(*actions: Action) -> Make:
    return lambda save: done(save, *actions)


MIXED = SaveMix(MIX, (CardShare(LINE, 10_000),), "ww")
STATES: dict[str, Make] = {
    "as_it_is": after(), **{f"{n}_of_each": holding(n) for n in (0, 1, 3, 10_000)},
    "own_mix": after(MIXED, RunMix(PLAYER, MIX)), "rules_mix": after(MIXED, SetRules(PLAYER, (MixRule(Otherwise(), MIX),))),
    "queues_mix": after(MIXED, SetQueue((QueuedMix(MIX, StoreAt(StoreId("dry_wood"), units(10**6))),))),
    "run": after(SetQueue((QueuedRun(LINE),), tapped=True)), "rules_line": after(SetRules(PLAYER, (TapRule(LOW, LINE),))),
}


def tap_of(save: Save, card: CardView) -> Action | None:
    """What the page would send. None: the hands are on it, it is in Next, or it asks something first."""
    queue, day = save.economy.orders.queue, save.economy.days.get(PLAYER, Day(None))
    if day.tap == card.card or card.most or card.settings or any(not isinstance(e, QueuedMix) and e.card == card.card for e in queue):
        return None
    if card.queue_as is Queueing.RUN:
        return SetQueue((QueuedRun(card.card), *queue), tapped=True)
    return Send(card.card, ()) if card.one_tap is CardTap.START or card.queue_as and card.lacks else None


def ready(card: CardView) -> bool:
    return card.lacks is None and (card.queue_as is Queueing.RUN or card.one_tap is CardTap.START)


def came(save: Save, card: CardId, tap: Action) -> str:
    got = act(save, catalogue()[0], save.economy.time, tap, save.actions)
    if not isinstance(got, Done):
        return "refused"
    was, now = (s.economy.cards.get(card, CardState()) for s in (save, got.save))
    hands, then = (s.economy.days.get(PLAYER, Day(None)).tap for s in (save, got.save))
    if then == card or isinstance(tap, Send) and now != was:
        return "starts"
    assert then == hands and in_next(got.save.economy.orders.queue, card) == in_next(save.economy.orders.queue, card) + 1, card
    return "waits in Next"


def due(card: CardView) -> tuple[bool, str]:
    """What a tap of it has to come to."""
    if ready(card):
        return True, "starts"
    hands = card.lacks and card.lacks.why is Why.BUSY and card.lacks.card
    return False, "waits in Next" if hands else "refused"


def seen(save: Save) -> dict[CardId, tuple[bool, str]]:
    return {c.card: (ready(c), came(save, c.card, tap)) for c in view(save, catalogue()[0]).cards if (tap := tap_of(save, c))}


def dues(save: Save) -> dict[CardId, tuple[bool, str]]:
    return {c.card: due(c) for c in view(save, catalogue()[0]).cards if tap_of(save, c)}


@pytest.fixture(scope="session", autouse=True)
def sheets() -> None:
    """Timed apart from the checks: the first to ask compiles them."""
    catalogue()


@pytest.mark.parametrize(("at", "state"), [(9200, name) for name in STATES] + [
    (at, name) for at in KEPT[1:] for name in ("as_it_is", "0_of_each", "3_of_each", "10000_of_each")])
def test_what_is_drawn_ready_starts_and_nothing_else_does(at: int, state: str) -> None:
    save = STATES[state](kept(at))
    got = seen(save)
    assert got and got == dues(save)


def test_the_states_hold_both_kinds_of_each() -> None:
    """The check above looks at a line and a job that start, a line that is short, and a job that was left while another has the hands."""
    bare, short, busy = seen(kept(9200)), seen(STATES["3_of_each"](kept(9200))), seen(kept(14480))
    assert bare[LINE] == (True, "starts") and any(card != LINE and got == (True, "starts") for card, got in bare.items())
    assert short[SHORT] == (False, "refused") and busy[REST] == (False, "waits in Next")


def test_a_line_that_is_short_says_of_what() -> None:
    """A tap that was drawn ready while the store still held it comes too late, and leaves Next as it was."""
    save = STATES["3_of_each"](kept(9200))
    row = next(c for c in view(save, catalogue()[0]).cards if c.card == SHORT)
    assert row.lacks and row.lacks.why is Why.SHORT
    [(store, held, need)] = row.inputs
    assert held == units(3) and row.lacks.short == ((store, need - units(3)),)
    assert act(save, catalogue()[0], save.economy.time, SetQueue((QueuedRun(SHORT),), tapped=True), save.actions) == row.lacks


def test_a_tap_that_a_rule_came_before_waits_in_the_place_before_the_rules() -> None:
    """Ruling 914."""
    made, drawn = catalogue()[0], kept(9200)
    late = done(drawn, SetRules(PLAYER, (TapRule(LOW, LINE),)))
    assert next(c.lacks for c in view(drawn, made).cards if c.card == OTHER) is None
    got = act(late, made, late.economy.time + 3, SetQueue((QueuedRun(OTHER),), tapped=True), late.actions)
    assert isinstance(got, Done), got
    assert (got.save.economy.days[PLAYER].tap, got.save.economy.orders.queue) == (LINE, (QueuedRun(OTHER, taps=1, before_rules=True),))
