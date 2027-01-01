"""While a rule has the hands one tap goes before it, at the end of its round or step, and every further one waits in Next (SC75, ruling 914)."""
from dataclasses import replace
from functools import reduce

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import PLAYER, EffectId
from ashfall_app.economy.limits.rooms import RULED
from ashfall_app.economy.state import AmountMark, CardShare, Claim, Mix, MixRule, OnStore, Queued, QueuedHours, QueuedRun, TapRule, QueuedTap
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE as ONE
from ashfall_app.game.actions import SetQueue, SetRules
from ashfall_app.game.save import Save, decode, encode
from tests.game.taps.test_a_step import FLOOR, TRACK, others
from tests.game.taps.test_a_step import made as made
from tests.game.taps.test_a_step import builds as builds
from tests.game.taps.test_a_step import town as town
from tests.game.taps.test_a_step import whole as whole
from tests.game.taps.test_next_counts import counts, tap
from tests.game.taps.test_next_takes_all import HOLDS
from tests.game.taps.test_tap_a_build import SNARES, WOOD, did, hands, on

STONES = StoreId("stones")
RULES = pytest.mark.parametrize(("rule", "left"), ((FLOOR, ()), (SNARES, ()), (FLOOR, (SNARES,))), ids=("step", "round", "step_and_a_round_left_before"))
TAPS = pytest.mark.parametrize("card", (TRACK, WOOD), ids=("build", "line"))


def ruled(save: Save, made: Catalogue, *cards: CardId) -> Save:
    return on(did(save, made, SetRules(PLAYER, tuple(TapRule(HOLDS, card) for card in cards))), made, 60)


def placed(save: Save) -> list[CardId]:
    return [entry.card for entry in save.economy.orders.queue if isinstance(entry, QueuedTap | QueuedRun) and entry.before_rules]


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
def test_a_tap_waits_for_the_end_of_the_rules_round_and_then_the_rule_goes_on(town: Save, made: Catalogue, rule: CardId, left: tuple[CardId, ...], card: CardId) -> None:
    """Not after the rest of a round that another rule began and left, too."""
    began = ruled(ruled(town, made, *left), made, rule) if left else town
    save = tap(ruled(began, made, rule, *left), made, card)
    assert placed(save) == [card] and on_now(save) == rule and counts(save) == [(card, 1)]
    assert turns(save, made, 3) == [rule, card, rule]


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


def test_an_answers_hours_with_a_tap_between_two_steps_come_to_the_same_away_as_watched(town: Save, made: Catalogue) -> None:
    """96d. The rule's job pays with all there is of its store, which runs dry."""
    now = town.economy.time
    claim = Claim(EffectId("owed"), PLAYER, Segment(now, 0, 0), 3600, words="a")
    orders = replace(town.economy.orders, queue=(QueuedHours(claim.source, now),))
    stores = {**town.economy.stores, STONES: put(48 * ONE, now)}
    save = on(replace(town, economy=replace(town.economy, claims=(claim,), orders=orders, stores=stores)), made, 60)
    dry = TapRule(OnStore(STONES, True, AmountMark(2 * ONE), AmountMark(ONE)), FLOOR)
    save = tap(did(save, made, SetRules(PLAYER, (dry,))), made, WOOD)
    assert placed(save) == [WOOD]
    paid = on(save, made, 2400)
    assert paid.economy.cards[FLOOR].paid and paid.economy.stores[STONES].start_value < 2 * ONE
    once = on(save, made, 9600)
    assert once.economy == on(paid, made, 7200).economy and not once.economy.claims


@pytest.mark.parametrize("rule", (TapRule(HOLDS, FLOOR), TapRule(HOLDS, SNARES), MixRule(HOLDS, MixId("one"))), ids=("step", "round", "mix"))
def test_an_answers_hours_take_turns_with_a_rule_that_is_always_due(town: Save, made: Catalogue, rule: TapRule | MixRule) -> None:
    """1202: a step, a round of the rule's, and the next step, the same away as watched. Without the turns nothing of them is ever worked."""
    now = town.economy.time
    claim = Claim(EffectId("owed"), PLAYER, Segment(now, 0, 0), 1800, words="a")
    mixes = (*town.economy.mixes, Mix(MixId("one"), "", (CardShare(SNARES, 10_000),)))
    ruled = did(replace(town, economy=replace(town.economy, mixes=mixes)), made, SetRules(PLAYER, (rule,)))
    orders = replace(ruled.economy.orders, queue=(QueuedHours(claim.source, now),))
    save = replace(ruled, economy=replace(ruled.economy, claims=(claim,), orders=orders))
    seen, watched, n = list[bool](), save, 0
    while watched.economy.claims and n < 16:
        n += 1
        watched = on(watched, made, 600)
        works = any(isinstance(e, QueuedHours) and e.to is not None for e in watched.economy.orders.queue)
        if works != (seen and seen[-1]):
            seen.append(works)
    assert seen.count(True) > 1 and not watched.economy.claims
    assert on(save, made, n * 600).economy == watched.economy
