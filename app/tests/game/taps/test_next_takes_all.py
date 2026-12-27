"""Next and the rules take any job that has the player's hands, and any mix, after the opening too (SC23, SC75)."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Fact
from ashfall_app.design.ids import PLAYER, StateId
from ashfall_app.economy.cards import state_of
from ashfall_app.economy.state import AmountMark, CardShare, CardState, MixRule, OnStore, Queued, QueuedMix, QueuedRun, QueuedTap, StoreAt, TapRule, Trip
from ashfall_app.economy.stores import amount_in, put
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE as ONE
from ashfall_app.game.actions import SaveMix, Send, SetQueue, SetRules, Why
from ashfall_app.game.api import view
from ashfall_app.game.save import Save, decode, encode
from tests.economy.small import HOUR
from tests.game.taps.test_tap_a_build import MIX, WOOD, did, hands, on, round_of, seen
from tests.game.taps.test_tap_a_build import made as builds
from tests.game.taps.test_tap_a_build import town as built
from tests.story.conftest import made as whole

__all__ = ["builds", "built", "whole"]
FLOOR, ROOFS, BEDS, OTHER = CardId("larder_floor"), CardId("shovel_roofs"), CardId("warm_beds"), MixId("other")
STONES = StoreId("stones")
HALF = 7 * HOUR
"""The rule's build is 9.5 hours of work to a stage, and the entries behind it have their turn when one is done."""
HOLDS = OnStore(StoreId("clay"), True, AmountMark(2 * ONE), AmountMark(ONE))
"""It holds all through: no job here takes any."""


@pytest.fixture(scope="module")
def made(whole: Catalogue) -> Catalogue:
    names = [CardId(c) for c in ("field_track", "larder_floor", "wall_gap", "cut_wood", "walk_snares", "dig_roots", "shovel_roofs", "warm_beds")]
    return replace(whole, cards={**whole.cards, **{c: replace(whole.cards[c], when=ALWAYS, needs={}, full_heat=False) for c in names}})


@pytest.fixture(scope="module")
def town(built: Save, made: Catalogue) -> Save:
    """With the mix that is on and another for the rules, and something of all that a job here takes."""
    takes = {s for c in (ROOFS, BEDS) for case in made.cards[c].inputs for s in case.value if s in made.stores}
    save = replace(built, economy=replace(built.economy, stores={**built.economy.stores, **{s: put(60 * ONE, built.economy.time) for s in takes}}))
    return did(save, made, SaveMix(OTHER, (CardShare(CardId("dig_roots"), 10_000),), "o"))


def queue(save: Save, made: Catalogue, *entries: Queued) -> Save:
    return did(save, made, SetQueue(entries))


def ruled(save: Save, made: Catalogue, *rules: TapRule | MixRule) -> Save:
    return did(save, made, SetRules(PLAYER, rules))


def with_stones(save: Save, n: int) -> Save:
    return replace(save, economy=replace(save.economy, stores={**save.economy.stores, STONES: put(n * ONE, save.economy.time)}))


@pytest.mark.parametrize("card", (ROOFS, BEDS))
def test_an_everyday_job_that_is_no_line_is_tapped_by_an_entry_and_by_a_rule(town: Save, made: Catalogue, card: CardId) -> None:
    n = state_of(town.economy, card).stage
    listed = queue(town, made, QueuedTap(card))
    assert hands(listed) == hands(ruled(town, made, TapRule(HOLDS, card))) == card
    ready = seen(listed, made, card).ready_at
    assert ready is not None
    end = on(listed, made, ready - listed.economy.time)
    assert state_of(end.economy, card).stage > n and not end.economy.orders.queue and hands(end) is None
    assert view(end, made).days[0].running == MIX


@pytest.mark.parametrize("how", ("entry", "rule"))
def test_a_build_gets_the_hands_and_is_paid_for_once(town: Save, made: Catalogue, how: str) -> None:
    """As the player's own tap of it does. One time in Next is one step, so an entry with as many as the stage has ends the stage."""
    tapped = did(town, made, Send(FLOOR, ()))
    entry = QueuedTap(FLOOR, times=seen(town, made, FLOOR).steps or 1)
    sent = queue(town, made, entry) if how == "entry" else ruled(town, made, TapRule(HOLDS, FLOOR))
    assert hands(sent) == FLOOR and sent.economy.cards == tapped.economy.cards and sent.economy.stores == tapped.economy.stores
    ready = seen(tapped, made, FLOOR).ready_at
    assert ready is not None and seen(sent, made, FLOOR).ready_at == ready
    almost = on(sent, made, ready - sent.economy.time - 1)
    assert amount_in(almost.economy, STONES) == amount_in(sent.economy, STONES), "no step after the first pays again"
    end = on(sent, made, ready - sent.economy.time)
    assert state_of(end.economy, FLOOR).stage == 1 and not end.economy.orders.queue
    assert hands(end) == (None if how == "entry" else FLOOR), "a rule that holds goes on with its next stage"


@pytest.mark.parametrize("how", ("entry", "rule"))
def test_one_that_is_short_waits_for_its_store_and_then_has_the_hands(town: Save, made: Catalogue, how: str) -> None:
    poor = with_stones(town, 0)
    assert seen(poor, made, FLOOR).may_queue
    poor = queue(poor, made, QueuedTap(FLOOR)) if how == "entry" else ruled(poor, made, TapRule(HOLDS, FLOOR))
    waits = on(poor, made, 60)
    assert hands(waits) is None and state_of(waits.economy, FLOOR).work is None
    paid = on(with_stones(waits, 60), made, 1)
    assert hands(paid) == FLOOR and amount_in(paid.economy, STONES) < 60 * ONE


def test_a_build_that_was_left_waits_for_a_rules_mix(town: Save, made: Catalogue) -> None:
    after = on(did(town, made, Send(FLOOR, ())), made, 660)
    assert hands(after) is None and state_of(after.economy, FLOOR).work is not None
    ruling = ruled(after, made, MixRule(HOLDS, OTHER))
    listed = queue(ruling, made, QueuedTap(FLOOR))
    assert hands(listed) is None and view(listed, made).days[0].running == OTHER
    assert hands(ruled(listed, made)) == FLOOR


def test_a_line_that_was_left_waits_for_a_rules_mix(town: Save, made: Catalogue) -> None:
    begun = queue(ruled(town, made, MixRule(HOLDS, OTHER)), made, QueuedRun(WOOD))
    economy = replace(begun.economy, orders=replace(begun.economy.orders, queue=(QueuedRun(WOOD, 10**6, 10**9),)))
    assert hands(on(replace(begun, economy=economy), made, 1)) is None


def test_a_rule_waits_while_a_build_from_next_has_the_hands(town: Save, made: Catalogue) -> None:
    sent = ruled(queue(town, made, QueuedTap(FLOOR)), made, TapRule(HOLDS, ROOFS))
    assert hands(sent) == hands(on(sent, made, 60)) == FLOOR


def test_nothing_is_begun_or_paid_for_while_the_player_is_out(town: Save, made: Catalogue) -> None:
    trip = next(c.id for c in made.cards.values() if c.hours_out)
    gone = CardState(trip=Trip((PLAYER,), (), town.economy.time, town.economy.time + HOUR, {}))
    away = replace(town, economy=replace(town.economy, cards={**town.economy.cards, trip: gone}))
    assert not seen(with_stones(away, 0), made, FLOOR).may_queue
    for sent in (queue(away, made, QueuedTap(FLOOR)), queue(away, made, QueuedRun(WOOD)), ruled(away, made, TapRule(HOLDS, FLOOR)), ruled(away, made, TapRule(HOLDS, WOOD))):
        assert hands(sent) is None and state_of(sent.economy, FLOOR).work is None


def test_a_mix_of_later_jobs_runs_from_next_until_its_store_is_there(town: Save, made: Catalogue) -> None:
    roots = StoreId("roots")
    level = amount_in(town.economy, roots) + 2 * ONE
    sent = queue(town, made, QueuedMix(OTHER, StoreAt(roots, level)))
    assert view(sent, made).days[0].running == OTHER
    end = on(sent, made, 6 * HOUR)
    assert not end.economy.orders.queue and view(end, made).days[0].running == MIX


@pytest.mark.parametrize("card", (CardId("walk_snares"), ROOFS, FLOOR))
def test_a_job_can_go_in_next_while_a_round_has_the_hands(town: Save, made: Catalogue, card: CardId) -> None:
    busy = on(did(town, made, round_of(town, WOOD)), made, 5)
    tile = seen(busy, made, card)
    assert tile.lacks is not None and tile.lacks.why is Why.BUSY and tile.may_queue
    assert not seen(busy, made, WOOD).may_queue


@pytest.fixture(scope="module")
def absences(town: Save, made: Catalogue) -> tuple[Save, Save, Save]:
    """A town, and it after one absence of seven hours and after one of fourteen.
    Rules on a job, a line and a mix whose store runs out and comes back, over entries of each kind, two of which wait for a store."""
    dig, wood = CardId("dig_roots"), StoreId("damp_wood")
    there = amount_in(town.economy, wood)
    save = ruled(with_stones(town, 0), made, TapRule(OnStore(wood, False, AmountMark(there + 2 * ONE), AmountMark(there + 4 * ONE)), WOOD),
                 MixRule(OnStore(StoreId("roots"), False, AmountMark(3 * ONE), AmountMark(5 * ONE)), OTHER), TapRule(HOLDS, CardId("wall_gap")))
    save = queue(save, made, QueuedTap(FLOOR), QueuedTap(ROOFS), QueuedRun(dig),
                 QueuedTap(CardId("field_track")), QueuedMix(OTHER, StoreAt(StoreId("roots"), 40 * ONE)))
    save = did(save, made, SaveMix(MIX, (CardShare(CardId("scavenge"), 5_000), CardShare(WOOD, 5_000)), "m"))
    save = decode(encode(save))
    return save, on(save, made, HALF), on(save, made, 2 * HALF)


@pytest.mark.parametrize("half", (0, 1))
def test_later_jobs_in_next_and_in_rules_are_the_same_town_in_one_absence_and_in_thirty(absences: tuple[Save, Save, Save], made: Catalogue, half: int) -> None:
    """Fifteen short ones to each half; the second half ends as the one absence of fourteen hours does."""
    often = absences[half]
    for _ in range(15):
        often = on(often, made, HALF // 15)
    assert often.economy == absences[half + 1].economy


def test_that_town_saw_an_entry_and_a_rule_get_their_builds(absences: tuple[Save, Save, Save]) -> None:
    end = absences[2].economy
    assert [entry.card for entry in end.orders.queue if isinstance(entry, QueuedTap)] == [FLOOR], "it alone still waits"
    assert state_of(end, CardId("wall_gap")).stage > 0, "the rule's build got its store on the way"

def test_a_begun_job_that_has_closed_keeps_nothing_from_what_stands_behind_it(town: Save, made: Catalogue) -> None:
    begun = on(queue(town, made, QueuedTap(ROOFS), QueuedTap(FLOOR)), made, 60)
    assert hands(begun) == ROOFS
    shut = replace(made, cards={**made.cards, ROOFS: replace(made.cards[ROOFS], when=Atom(Fact.STATE, StateId("nothing_sets_this")))})
    assert hands(on(decode(encode(begun)), shut, 1)) == FLOOR
    assert hands(on(decode(encode(ruled(begun, made, TapRule(HOLDS, ROOFS)))), shut, 1)) == FLOOR
