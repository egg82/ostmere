"""A tap of a card that cures a need, while another tapped card has the hands (main's design/orders/cure-cut-in.txt, "CURE CUT-IN")."""
from collections.abc import Callable
from dataclasses import replace
from fractions import Fraction
from typing import Any

import pytest

from ashfall_app.design.cards import Again, ByCrew, Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.effects import PersonTarget
from ashfall_app.design.ids import OPENING, PLAYER, StateId
from ashfall_app.design.opening.needs import Need, NeedFill, NeedTold, Tone
from ashfall_app.design.parts.levels import Level, Measures
from ashfall_app.design.records import Screen, StateDef, StateKind
from ashfall_app.economy.state import AmountMark, CardShare, Day, Mix, MixRule, OnStore, Otherwise, QueuedTap, TapRule
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import Refusal, Send, Why
from ashfall_app.game.api import Done, act, advance, view, visit
from ashfall_app.game.save import Save
from tests.economy.small import HAND_HOUR, HOUR
from tests.game.joined import book, job, start

FIRST, MEAL, NAP, SECOND = (CardId(c) for c in ("first", "meal", "nap", "second"))
FULL = StoreId("fullness")
HUNGRY = StateDef(StateId("hungry"), StateKind.FLAG, (), None, None, measured=True,
                  level=Level(Measures.NEED, "fullness", True, Fraction(3), Fraction(6)))
TIRED = replace(HUNGRY, id=StateId("tired"), level=Level(Measures.NEED, "energy", True, Fraction(3), Fraction(6)))


WORDS = tuple(Screen("ui-words", f"{what}:{state}", ALWAYS, {"text": "{pct}"}) for what in ("need", "need_cost") for state in ("hungry", "tired"))


def tapped_card(name: str, hours: int, **more: Any) -> Card:
    return replace(job(name, hours), **{"stages": None, "again": Again.TAP, "stretch": OPENING, "doer": ByCrew(PersonTarget(PLAYER)), **more})


def told(state: StateDef, tone: Tone) -> NeedTold:
    return NeedTold(state.id, ALWAYS, tone, Fraction(1))


def made(**first: Any) -> Catalogue:
    """The first job takes three hours. A meal and a nap take one, and each ends a need."""
    cards = (tapped_card("first", 3, **first), tapped_card("meal", 1, brings={FULL: Fraction(5)}), tapped_card("nap", 1), tapped_card("second", 1))
    got = book(*cards, states=(HUNGRY, TIRED))
    needs = (Need(FULL, None, None, told(HUNGRY, Tone.HUNGRY)),
             Need(StoreId("energy"), NeedFill(None, NAP, Fraction(5)), None, told(TIRED, Tone.TIRED)))
    return replace(got, needs=needs, stores=got.stores | {FULL, StoreId("energy")}, screens=(Screen("pages", "town", ALWAYS, {"name": "the town"}), *WORDS))


def tap(save: Save, catalogue: Catalogue, card: CardId, at: int) -> Save:
    got = act(save, catalogue, at, Send(card, ()), save.actions)
    assert isinstance(got, Done), got
    return got.save


def at_work(catalogue: Catalogue, fullness: int = 1, energy: int = 9, day: Day | None = None, mixes: tuple[Mix, ...] = ()) -> Save:
    """An hour into the first job."""
    save = start(catalogue, fullness=fullness, energy=energy)
    if day:
        save = replace(save, economy=replace(save.economy, mixes=mixes, days={**save.economy.days, PLAYER: day}))
    return visit(tap(visit(save, catalogue, HOUR, True).save, catalogue, FIRST, HOUR), catalogue, 2 * HOUR, True).save


def has_hands(save: Save) -> CardId | None:
    return save.economy.days[PLAYER].tap


STAGED: tuple[dict[str, Any], ...] = ({}, {"stages": 2})
"""A card that a share can start, and one that it can't."""


@pytest.mark.parametrize("first", STAGED)
def test_a_cure_of_a_need_that_shows_takes_the_hands_and_the_job_goes_to_the_queues_front_with_what_was_done(first: dict[str, Any]) -> None:
    catalogue = made(**first)
    save = tap(at_work(catalogue), catalogue, MEAL, 2 * HOUR)
    assert has_hands(save) == MEAL
    assert save.economy.orders.queue == (QueuedTap(MEAL, began=0, taps=1), QueuedTap(FIRST, taps=1))
    work = save.economy.cards[FIRST].work
    assert work is not None and work.start_value == HAND_HOUR


@pytest.mark.parametrize("cuts", [(), (3,), (4,), (3, 4)])
@pytest.mark.parametrize("first", STAGED)
def test_the_job_has_the_hands_again_after_the_cure_and_ends_later_by_as_long_as_the_cure_took(first: dict[str, Any], cuts: tuple[int, ...]) -> None:
    catalogue = made(**first)
    save = tap(at_work(catalogue), catalogue, MEAL, 2 * HOUR)
    for hours in (*cuts, 5):
        save = advance(save, catalogue, hours * HOUR - 1).save
        assert has_hands(save) == (MEAL if hours == 3 else FIRST)
        assert save.economy.cards[FIRST].stage == 0
    save = advance(save, catalogue, 5 * HOUR).save
    assert (save.economy.cards[FIRST].stage, save.economy.cards[MEAL].stage) == (1, 1)
    assert save.economy.orders.queue == ()


@pytest.mark.parametrize("first", STAGED)
def test_a_cut_anywhere_and_a_page_left_open_give_the_same_save(first: dict[str, Any]) -> None:
    catalogue = made(**first)
    cut = tap(at_work(catalogue), catalogue, MEAL, 2 * HOUR)
    whole = advance(cut, catalogue, 6 * HOUR).save.economy
    for at in (2 * HOUR + 1, 3 * HOUR - 1, 3 * HOUR, 3 * HOUR + 1, 5 * HOUR - 1, 5 * HOUR):
        assert advance(advance(cut, catalogue, at).save, catalogue, 6 * HOUR).save.economy == whole
        seen = visit(visit(cut, catalogue, at, True).save, catalogue, 6 * HOUR, True).save.economy
        assert (seen.stores, seen.days, seen.orders) == (whole.stores, whole.days, whole.orders)


def test_a_card_that_the_need_names_as_its_filler_is_a_cure_too() -> None:
    catalogue = made()
    assert has_hands(tap(at_work(catalogue, fullness=9, energy=1), catalogue, NAP, 2 * HOUR)) == NAP


@pytest.mark.parametrize(("fullness", "card", "unfelt"), [(9, MEAL, "hungry"), (1, SECOND, None), (1, NAP, "tired")])
def test_a_cure_whose_need_does_not_show_and_a_card_that_is_no_cure_wait_in_next(fullness: int, card: CardId, unfelt: StateId | None) -> None:
    catalogue = made()
    save = at_work(catalogue, fullness=fullness)
    assert next(c.lacks for c in view(save, catalogue).cards if c.card == card) == Refusal(Why.BUSY, card=FIRST, unfelt=unfelt)
    after = tap(save, catalogue, card, 2 * HOUR)
    assert (has_hands(after), after.economy.orders.queue) == (FIRST, (QueuedTap(FIRST, began=0, taps=1), QueuedTap(card, taps=1)))


def test_one_cure_does_not_cut_in_on_another() -> None:
    catalogue = made()
    save = visit(start(catalogue, fullness=1, energy=1), catalogue, HOUR, True).save
    save = tap(save, catalogue, NAP, HOUR)
    after = tap(save, catalogue, MEAL, HOUR)
    assert (has_hands(after), after.economy.orders.queue) == (NAP, (QueuedTap(NAP, began=0, taps=1), QueuedTap(MEAL, taps=1)))


def test_the_view_offers_the_cure_and_not_the_rest() -> None:
    catalogue = made()
    lacks = {c.card: c.lacks for c in view(at_work(catalogue), catalogue).cards}
    assert (lacks[MEAL], lacks[SECOND]) == (None, Refusal(Why.BUSY, card=FIRST))


ON = OnStore(StoreId("fat"), False, AmountMark(units(100)), AmountMark(units(200)))


def listed(s: Save, *queue: QueuedTap) -> Save:
    return replace(s, economy=replace(s.economy, orders=replace(s.economy.orders, queue=queue)))


def by_entry(s: Save) -> Save:
    """An entry of Next runs FIRST."""
    return listed(s, QueuedTap(SECOND), QueuedTap(FIRST, began=0))


def by_rule(s: Save, card: CardId = FIRST) -> Save:
    """A rule that is on has the card. For FIRST it is what runs it, so no entry does."""
    s = listed(s) if card == FIRST else s
    return replace(s, economy=replace(s.economy, days={PLAYER: replace(s.economy.days[PLAYER], rules=(TapRule(ON, card),), on=(0,))}))


@pytest.mark.parametrize(("own", "kept"), [(by_entry, (QueuedTap(FIRST), QueuedTap(SECOND))), (by_rule, ())])
def test_a_job_that_an_entry_or_a_rule_that_is_on_has_gets_no_second_entry(own: Callable[[Save], Save], kept: tuple[QueuedTap, ...]) -> None:
    catalogue = made()
    save = own(at_work(catalogue))
    assert tap(save, catalogue, MEAL, 2 * HOUR).economy.orders.queue == (QueuedTap(MEAL, began=0, taps=1), *kept)


def test_a_tapped_job_comes_back_before_a_rule_that_is_on_taps_its_card() -> None:
    """Ruling 917."""
    catalogue = made()
    save = advance(tap(by_rule(at_work(catalogue), SECOND), catalogue, MEAL, 2 * HOUR), catalogue, 3 * HOUR + 1).save
    assert (has_hands(save), save.economy.cards[FIRST].stage, save.economy.orders.queue) == (FIRST, 0, (QueuedTap(FIRST, began=0, taps=1),))
    assert has_hands(advance(save, catalogue, 5 * HOUR + 1).save) == SECOND


@pytest.mark.parametrize("first", STAGED)
def test_the_job_has_the_hands_again_before_a_rules_mix(first: dict[str, Any]) -> None:
    catalogue = made(**first)
    mix = Mix(MixId("m"), "m", (CardShare(SECOND, 10_000),))
    save = tap(at_work(catalogue, day=Day(None, (MixRule(Otherwise(), mix.id),)), mixes=(mix,)), catalogue, MEAL, 2 * HOUR)
    assert has_hands(advance(save, catalogue, 3 * HOUR + 1).save) == FIRST
    assert advance(save, catalogue, 5 * HOUR).save.economy.cards[FIRST].stage == 1
