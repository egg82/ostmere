"""A tap that went before a rule and is cut in on by a cure has its place again: its rest goes on after the cure and before the rule's next round
(SC75, rulings 914 and 917)."""
from dataclasses import replace
from fractions import Fraction
from functools import reduce

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.ids import PLAYER, StateId
from ashfall_app.economy.state import AmountMark, NeedIs, OnStore, Queued, QueuedMix, QueuedRun, QueuedTap, Rule, TapRule
from ashfall_app.economy.stores import amount_in
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import Action, Send, SetQueue, SetRules
from ashfall_app.game.api import Done, act, advance, visit
from ashfall_app.game.save import Save, decode, encode
from tests.economy.small import HOUR
from tests.game.joined import start
from tests.game.opening.cut_in.test_cut_in import FIRST, MEAL, SECOND, has_hands
from tests.game.opening.cut_in.test_line_cures import BREW, CHOP
from tests.game.opening.cut_in.test_line_cures import made as jobs

ORE = StoreId("ore")
HOLDS = TapRule(OnStore(StoreId("fat"), False, AmountMark(units(100)), AmountMark(units(200))), SECOND)
EATS = TapRule(NeedIs(StateId("hungry")), MEAL)
LASTS = {FIRST: 3 * HOUR, CHOP: HOUR}
JOBS = pytest.mark.parametrize("card", (FIRST, CHOP), ids=("job", "line"))
CURES = pytest.mark.parametrize("cure", (MEAL, BREW), ids=("cure", "cure_line"))


def _made() -> Catalogue:
    """FIRST is paid for as it begins. A rule's round of SECOND, a meal and a brew take an hour each."""
    got = jobs()
    return replace(got, cards={**got.cards, FIRST: replace(got.cards[FIRST], inputs=(Case(ALWAYS, {ORE: Fraction(5)}),))})


MADE = _made()


def did(save: Save, action: Action) -> Save:
    got = act(save, MADE, save.economy.time, action, save.actions)
    assert isinstance(got, Done), (action, got)
    return got.save


def tap(save: Save, card: CardId) -> Save:
    if MADE.cards[card].standing:
        return did(save, SetQueue((QueuedRun(card), *save.economy.orders.queue), tapped=True))
    return did(save, Send(card, ()))


def on(save: Save, seconds: int) -> Save:
    return advance(save, MADE, save.economy.time + seconds).save


def begun(card: CardId, *rules: Rule) -> Save:
    """Half an hour into the round of a tap that waited for the end of the rule's, if there is one."""
    save = visit(start(MADE, fullness=1, energy=9, ore=8), MADE, HOUR, True).save
    save = tap(did(save, SetRules(PLAYER, rules)), card)
    if rules:
        assert has_hands(save) == SECOND and [e.before_rules for e in jobs_in(save)] == [True]
        save = on(save, HOUR)
    save = on(save, HOUR // 2)
    assert has_hands(save) == card and [e.before_rules for e in jobs_in(save)] == [False]
    return save


def jobs_in(save: Save) -> list[QueuedTap | QueuedRun]:
    return [entry for entry in save.economy.orders.queue if not isinstance(entry, QueuedMix)]


def rows(save: Save) -> list[tuple[CardId, int, bool]]:
    return [(entry.card, entry.times, entry.before_rules) for entry in jobs_in(save)]


def turns(save: Save, *after: int) -> list[CardId | None]:
    """Whose the hands are, a minute past each of those seconds from now."""
    return [has_hands(on(save, seconds + 60)) for seconds in after]


@JOBS
@CURES
def test_its_rest_goes_on_after_the_cure_and_then_the_rule_has_the_hands(card: CardId, cure: CardId) -> None:
    before = begun(card, HOLDS)
    save = tap(before, cure)
    assert has_hands(save) == cure and rows(save) == [(cure, 1, False), (card, 1, True)] and decode(encode(save)) == save
    rest = LASTS[card] - HOUR // 2
    assert turns(save, 0, HOUR, HOUR + rest - 120, HOUR + rest) == [cure, card, card, SECOND], "what was done of it is kept"
    assert rows(on(save, HOUR + rest + 60)) == []
    assert card != FIRST or amount_in(before.economy, ORE) < units(5), "its price couldn't be paid again"


@JOBS
def test_with_another_tap_in_the_place_it_is_the_first_of_next(card: CardId) -> None:
    other = CHOP if card == FIRST else FIRST
    save = tap(tap(begun(card, HOLDS), other), MEAL)
    assert [(c, placed) for c, _, placed in rows(save)] == [(MEAL, False), (card, False), (other, True)]
    assert turns(save, 0, HOUR, 2 * HOUR) == [MEAL, SECOND, other], "the rule has its one round between two taps (917)"
    assert rows(did(save, SetRules(PLAYER, ())))[1][0] == card


@JOBS
def test_with_no_rule_on_it_is_the_first_of_next(card: CardId) -> None:
    save = tap(begun(card), MEAL)
    assert rows(save) == [(MEAL, 1, False), (card, 1, False)] and turns(save, 0, HOUR) == [MEAL, card]


@JOBS
def test_only_the_round_that_had_begun_has_the_place_and_it_keeps_what_was_done(card: CardId) -> None:
    before = begun(card, HOLDS)
    entry = before.economy.orders.queue[0]
    assert not isinstance(entry, QueuedMix)
    asked: Queued = replace(entry, times=3)
    save = tap(did(before, SetQueue((asked,))), MEAL)
    assert rows(save) == [(MEAL, 1, False), (card, 1, True), (card, 2, False)]
    assert [entry.taps for entry in jobs_in(save)] == [1, 1, 0]
    rest = LASTS[card] - HOUR // 2
    assert turns(save, HOUR, HOUR + rest - 120, HOUR + rest) == [card, card, SECOND]
    assert rows(on(save, HOUR + rest + 60)) == [(card, 2, False)]


@JOBS
def test_a_rule_never_cuts_in_on_a_tapped_round_one_on_a_need_that_shows_neither(card: CardId) -> None:
    save = did(begun(card, HOLDS), SetRules(PLAYER, (EATS, HOLDS)))
    rest = LASTS[card] - HOUR // 2
    assert turns(save, 0, rest - 120, rest) == [card, card, MEAL]


@JOBS
def test_one_long_absence_and_thirty_short_ones_give_one_town(card: CardId) -> None:
    save = tap(begun(card, HOLDS), BREW)
    once, often = on(save, 30 * 1000), reduce(lambda s, _: on(s, 1000), range(30), save)
    assert once.economy == often.economy
