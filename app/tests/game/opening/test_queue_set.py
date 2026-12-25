"""The player sets the opening's queue, and it goes on with the page closed (ruling 463)."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.cards import Again, ByCrew
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Op
from ashfall_app.design.effects import PersonTarget
from ashfall_app.design.ids import OPENING, PLAYER
from ashfall_app.economy.state import AmountMark, MixRule, OnStore, Otherwise, Queued, QueuedMix, QueuedRun, QueuedTap, SkillAt, StoreAt, StoreShare, TapRule, Until
from ashfall_app.engine.core.ids import CardId, MixId, SkillId, StoreId
from ashfall_app.game.actions import Action, DeleteMix, Refusal, SaveMix, SetQueue, SetRules, Why
from ashfall_app.game.api import Done, act, advance, view
from ashfall_app.game.save import Save, decode, encode
from tests.economy.small import HOUR
from tests.economy.hands.test_hands import job
from tests.economy.small import line as line_of
from tests.economy.towns import units
from tests.game.opening.test_refused_taps import LONG, RACK, made, there


def test_a_queued_card_that_is_short_starts_once_the_store_is_there_with_the_page_closed() -> None:
    catalogue = made(True)
    save = there(catalogue, ore=60)
    got = act(save, catalogue, HOUR, SetQueue((QueuedTap(RACK, 1), QueuedTap(RACK, 2))), save.actions)
    assert isinstance(got, Done) and decode(encode(got.save)) == got.save
    later = advance(got.save, catalogue, LONG).save
    assert later.economy.cards[RACK].stage >= 1 and len(later.economy.orders.queue) < 2


@pytest.mark.parametrize(("queue", "why"), [
    ((QueuedTap(CardId("nothing"), 1),), Why.UNKNOWN_CARD), ((QueuedMix(MixId("nothing"), StoreAt(StoreId("ore"), 1)),), Why.GONE),
    (tuple(QueuedTap(RACK, n) for n in range(1, 66)), Why.QUEUE_FULL)])
def test_what_the_queue_does_not_take_is_refused(queue: tuple[Queued, ...], why: Why) -> None:
    catalogue = made(True)
    save = there(catalogue, ore=60)
    assert act(save, catalogue, HOUR, SetQueue(queue), save.actions) == Refusal(why)


def test_a_card_that_is_not_the_openings_is_refused_and_64_entries_are_not() -> None:
    late, early = made(False), made(True)
    full = SetQueue(tuple(QueuedTap(RACK, n) for n in range(1, 65)))
    assert act(there(late, ore=60), late, HOUR, full, there(late, ore=60).actions) == Refusal(Why.NOT_OPENING)
    assert isinstance(act(there(early, ore=60), early, HOUR, full, there(early, ore=60).actions), Done)


def played(save: Save, catalogue: Catalogue, *actions: Action) -> Save:
    for action in actions:
        got = act(save, catalogue, HOUR, action, save.actions)
        assert isinstance(got, Done), got
        save = got.save
    return save


def test_a_rule_that_taps_is_refused_for_the_same_reasons() -> None:
    low = OnStore(StoreId("ore"), False, AmountMark(1), AmountMark(2))
    for catalogue, card, why in ((made(True), CardId("nothing"), Why.UNKNOWN_CARD), (made(False), RACK, Why.NOT_OPENING)):
        save = there(catalogue, ore=60)
        assert act(save, catalogue, HOUR, SetRules(PLAYER, (TapRule(low, card),)), save.actions) == Refusal(why)


def test_a_mix_that_an_entry_names_is_not_deleted_and_one_that_only_a_rule_names_is() -> None:
    catalogue, mine = made(True), MixId("mine")
    until = QueuedMix(mine, StoreAt(StoreId("ore"), 90 * 10**9))
    save = played(there(catalogue, ore=60), catalogue, SaveMix(mine, (), "mine"), SetRules(PLAYER, (MixRule(Otherwise(), mine),)), SetQueue((QueuedTap(RACK, 1), until)))
    assert act(save, catalogue, HOUR, DeleteMix(mine), save.actions) == Refusal(Why.QUEUED)
    freed = played(save, catalogue, SetQueue(()), DeleteMix(mine))
    assert freed.economy.mixes == () and freed.economy.days[PLAYER].rules == ()


def test_a_line_is_queued_as_a_run_and_a_card_with_a_bar_as_a_tap() -> None:
    catalogue, line = made(True), CardId("dig")
    whole = replace(catalogue, cards={**catalogue.cards, line: replace(line_of("dig", {"stone": 1}), stretch=OPENING, work_hh=(Case(ALWAYS, Fraction(2)),))})
    save = there(whole, ore=60)
    for wrong in (QueuedTap(line, 1), QueuedRun(RACK)):
        assert act(save, whole, HOUR, SetQueue((wrong,)), save.actions) == Refusal(Why.BAD_SHAPE)
    lined = played(save, whole, SetQueue((QueuedRun(line, 9),)))
    assert lined.economy.orders.queue == (QueuedRun(line),) and decode(encode(lined)) == lined
    half, done = (advance(lined, whole, at * HOUR).save.economy for at in (2, 3))
    assert half.orders.queue == (QueuedRun(line, HOUR * 1000),) and done.orders.queue == ()


def with_bars(save: Save, rule_level: int | None = None) -> tuple[Save, Catalogue]:
    """`kiln` waits for a stage that nobody works on, and `rest` has a bar for the hands. A rule taps `rest` too, at a level."""
    catalogue, asks = made(True), Atom(Fact.STAGE, RACK, Op.AT_LEAST, 1)
    bars = {CardId(n): replace(job(n, 2), stretch=OPENING, stages=None, again=Again.TAP, doer=ByCrew(PersonTarget(PLAYER))) for n in ("kiln", "rest", "bake")}
    bars[CardId("kiln")] = replace(bars[CardId("kiln")], needs={1: asks})
    whole = replace(catalogue, cards={**catalogue.cards, **bars})
    rules = () if rule_level is None else (TapRule(OnStore(StoreId("ore"), False, AmountMark(rule_level), AmountMark(units(95))), CardId("bake")),)
    return played(save, whole, SetRules(PLAYER, rules), SetQueue((QueuedTap(CardId("kiln"), 1), QueuedTap(CardId("rest"), 1)))), whole


def test_the_page_names_the_entry_past_a_stuck_head_that_has_the_hands() -> None:
    save, whole = with_bars(there(made(True), ore=60))
    later = advance(save, whole, HOUR + 60).save
    assert later.economy.days[PLAYER].tap == "rest" and view(later, whole).queue.on == 1


def test_the_page_names_no_entry_while_a_rule_has_the_hands() -> None:
    save, whole = with_bars(there(made(True), ore=60), units(90))
    later = advance(save, whole, HOUR + 60).save
    assert later.economy.days[PLAYER].tap == "bake" and view(later, whole).queue.on is None


@pytest.mark.parametrize(("until", "fits"), [
    (StoreShare(StoreId("ore"), 10_000), True), (StoreShare(StoreId("ore"), 0), False), (StoreShare(StoreId("ore"), 10_001), False),
    (StoreShare(StoreId("nothing"), 5000), False), (StoreAt(StoreId("ore"), -1), False), (SkillAt(SkillId("nothing"), 1), False)])
def test_what_a_mix_runs_until_has_to_be_there_to_reach(until: Until, fits: bool) -> None:
    catalogue, mine = made(True), MixId("mine")
    save = played(there(catalogue, ore=60), catalogue, SaveMix(mine, (), "mine"))
    got = act(save, catalogue, HOUR, SetQueue((QueuedMix(mine, until),)), save.actions)
    assert isinstance(got, Done) and decode(encode(got.save)) == got.save if fits else got == Refusal(Why.BAD_SHAPE)
