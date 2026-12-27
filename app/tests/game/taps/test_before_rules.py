"""While a rule has the hands one tap goes before it, at the end of its round or step, and every further one waits in Next (SC75, ruling 914)."""
from dataclasses import replace
from functools import reduce

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.limits.rooms import RULED
from ashfall_app.economy.state import Queued, QueuedMix, QueuedRun, QueuedTap, TapRule
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE as ONE
from ashfall_app.game.actions import SetQueue, SetRules
from ashfall_app.game.api import view
from ashfall_app.game.save import Save, decode, encode
from tests.game.taps.test_a_step import FLOOR, TRACK, freed, others
from tests.game.taps.test_a_step import builds as builds
from tests.game.taps.test_a_step import made as made
from tests.game.taps.test_a_step import town as town
from tests.game.taps.test_a_step import whole as whole
from tests.game.taps.test_next_counts import counts, tap
from tests.game.taps.test_next_takes_all import HOLDS
from tests.game.taps.test_tap_a_build import SNARES, WOOD, did, hands, on, seen

STONES = StoreId("stones")
RULES = pytest.mark.parametrize("rule", (FLOOR, SNARES), ids=("step", "round"))
TAPS = pytest.mark.parametrize("card", (TRACK, WOOD), ids=("build", "line"))


def ruled(save: Save, made: Catalogue, *cards: CardId) -> Save:
    return on(did(save, made, SetRules(PLAYER, tuple(TapRule(HOLDS, card) for card in cards))), made, 60)


def placed(save: Save) -> list[CardId]:
    return [entry.card for entry in save.economy.orders.queue if not isinstance(entry, QueuedMix) and entry.before_rules]


def turned(save: Save, made: Catalogue, n: int) -> tuple[list[CardId | None], Save]:
    """Whose the hands are, each time they go to another job."""
    out = [on_now(save)]
    for _ in range(120):
        if len(out) == n:
            break
        save = on(save, made, 300)
        if (now := on_now(save)) != out[-1]:
            out.append(now)
    return out, save


def turns(save: Save, made: Catalogue, n: int) -> list[CardId | None]:
    return turned(save, made, n)[0]


def on_now(save: Save) -> CardId | None:
    """A tap's, an entry's or a rule's, whose line of a later stretch has them with no tap."""
    return hands(save) or next((CardId(name.removeprefix(RULED)) for name in save.economy.tallies if name.startswith(RULED)), None)


@RULES
@TAPS
def test_a_tap_waits_for_the_end_of_the_rules_round_and_then_the_rule_goes_on(town: Save, made: Catalogue, rule: CardId, card: CardId) -> None:
    save = tap(ruled(town, made, rule), made, card)
    assert placed(save) == [card] and on_now(save) == rule and counts(save) == [(card, 1)]
    assert turns(save, made, 3) == [rule, card, rule]


@RULES
@TAPS
def test_every_further_tap_adds_to_next_which_comes_after_the_rule(town: Save, made: Catalogue, rule: CardId, card: CardId) -> None:
    save = reduce(lambda s, c: tap(s, made, c), (card, card, FLOOR, card), ruled(town, made, rule))
    assert placed(save) == [card] and counts(save) == [(card, 1), (card, 1), (FLOOR, 1), (card, 1)]
    assert seen(save, made, card).in_next == 3
    whose, later = turned(save, made, 3)
    assert whose == [rule, card, rule] and counts(later) == [(card, 1), (FLOOR, 1), (card, 1)]


@pytest.fixture(scope="module")
def started(town: Save, made: Catalogue) -> dict[CardId, Save]:
    """By the card of the one tap that went before a rule's round: the town as its own round has just started."""
    def start(card: CardId) -> Save:
        save = tap(ruled(town, made, SNARES), made, card)
        return next(s for s in (on(save, made, 300 * n) for n in range(1, 24)) if on_now(s) == card)
    return {card: start(card) for card in (TRACK, WOOD)}


@TAPS
def test_the_place_is_free_as_soon_as_the_tapped_round_starts(started: dict[CardId, Save], made: Catalogue, card: CardId) -> None:
    begun = started[card]
    assert placed(begun) == [] and counts(begun) == [(card, 1)]
    again = tap(begun, made, card)
    assert placed(again) == [card] and seen(again, made, card).in_next == 2
    assert turns(again, made, 4) == [card, SNARES, card, SNARES]


def test_add_to_next_never_takes_the_place_nor_does_a_list_that_says_so(town: Save, made: Catalogue) -> None:
    save = did(ruled(town, made, FLOOR), made, SetQueue((QueuedTap(TRACK, before_rules=True), QueuedRun(WOOD))))
    assert placed(save) == [] and counts(save) == [(TRACK, 1), (WOOD, 1)] and hands(on(save, made, 1200)) == FLOOR


@RULES
def test_a_tap_that_waits_there_runs_first_when_the_rule_lets_go(town: Save, made: Catalogue, rule: CardId) -> None:
    listed = did(ruled(town, made, rule), made, SetQueue((QueuedRun(WOOD),)))
    save = did(tap(listed, made, TRACK), made, SetRules(PLAYER, ()))
    assert turns(save, made, 3) == [rule, TRACK, WOOD]


def test_with_no_rule_taps_stand_in_order_and_one_that_comes_to_hold_goes_before_them(town: Save, made: Catalogue) -> None:
    save = reduce(lambda s, c: tap(s, made, c), (TRACK, WOOD, TRACK), town)
    assert placed(save) == [] and counts(save) == [(TRACK, 1), (WOOD, 1), (TRACK, 1)]
    assert turns(ruled(save, made, FLOOR), made, 2) == [TRACK, FLOOR] and counts(on(ruled(save, made, FLOOR), made, 7200)) == [(WOOD, 1), (TRACK, 1)]


def test_the_wire_has_the_place_and_the_rules_job(town: Save, made: Catalogue) -> None:
    save = tap(tap(ruled(town, made, FLOOR), made, TRACK), made, WOOD)
    rows = view(save, made).queue.rows
    assert [(r.entry.before_rules, r.after) for r in rows if not isinstance(r.entry, QueuedMix)] == [(True, FLOOR), (False, None)]
    begun = tap(freed(save, made), made, WOOD)
    first, *_ = [r for r in view(begun, made).queue.rows if not isinstance(r.entry, QueuedMix) and r.entry.before_rules]
    assert hands(begun) == TRACK and first.after == FLOOR


def test_a_sent_list_keeps_the_place_or_takes_it_out(town: Save, made: Catalogue) -> None:
    save = tap(tap(ruled(town, made, FLOOR), made, WOOD), made, WOOD)
    there = save.economy.orders.queue
    kept: tuple[Queued, ...] = (QueuedRun(WOOD, times=4), QueuedRun(WOOD, times=3, before_rules=True))
    got = did(save, made, SetQueue(kept)).economy.orders.queue
    assert got == (there[0], QueuedRun(WOOD, times=4, taps=1))
    assert did(save, made, SetQueue((QueuedRun(WOOD),))).economy.orders.queue == (there[1],)


def test_it_is_in_the_save(town: Save, made: Catalogue) -> None:
    save = tap(ruled(town, made, FLOOR), made, TRACK)
    assert decode(encode(save)) == save


LONG = ((FLOOR, WOOD), (SNARES, TRACK))


@pytest.fixture(scope="module")
def waiting(town: Save, made: Catalogue) -> dict[CardId, tuple[Save, Save, Save]]:
    """By the rule that has the hands: two taps of a job and one of the floor, behind a floor that somebody else is on. And that town after
    one absence of 15 times 400 seconds, and after one of 30 times."""
    helped = others(town, made, FLOOR)
    saves = {rule: reduce(lambda s, c: tap(s, made, c), (card, card, FLOOR), ruled(helped, made, rule)) for rule, card in LONG}
    return {rule: (save, on(save, made, 15 * 400), on(save, made, 30 * 400)) for rule, save in saves.items()}


@pytest.mark.parametrize("half", (0, 1))
@pytest.mark.parametrize(("rule", "card"), LONG, ids=("step", "round"))
def test_one_long_absence_and_thirty_short_ones_give_one_town(waiting: dict[CardId, tuple[Save, Save, Save]], made: Catalogue, rule: CardId, card: CardId, half: int) -> None:
    """Fifteen short ones to each half; the second half ends as the one long absence does."""
    towns = waiting[rule]
    assert reduce(lambda s, _: on(s, made, 400), range(15), towns[half]).economy == towns[half + 1].economy
    assert placed(towns[0]) == [card] and placed(towns[2]) == []


@pytest.mark.parametrize("over", (False, True), ids=("alone", "under_another"))
def test_one_that_cannot_pay_its_stage_keeps_the_place_while_the_rules_go_on(town: Save, made: Catalogue, over: bool) -> None:
    """And it goes at the end of a rule's round once the stores have it."""
    save = tap(ruled(town, made, SNARES, *((TRACK,) if over else ())), made, FLOOR)
    price = put(48 * ONE, 0).start_value
    short, paid = (replace(save, economy=replace(save.economy, stores={**save.economy.stores, STONES: put(n, save.economy.time)})) for n in (0, price))
    later = on(short, made, 4 * 3600)
    assert placed(later) == [FLOOR] and on_now(later) == SNARES
    assert turns(paid, made, 3) == [SNARES, FLOOR, SNARES]
