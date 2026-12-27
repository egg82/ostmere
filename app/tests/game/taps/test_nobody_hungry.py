"""SC23: a job that gives nothing but what fills a need doesn't run while nobody can have that need. No tap, mix, rule or entry of Next
takes its price then."""
from collections.abc import Sequence
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Fact
from ashfall_app.design.effects import StoreTarget
from ashfall_app.design.ids import PLAYER
from ashfall_app.economy.cards import Wait
from ashfall_app.economy.needs.cures import idle_need
from ashfall_app.economy.state import AmountMark, CardShare, OnStore, QueuedTap, TapRule
from ashfall_app.economy.stores import amount_in, put
from ashfall_app.engine.core.ids import CardId, MixId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE as ONE
from ashfall_app.game.actions import Action, RunMix, SaveMix, Send, SetQueue, SetRules, Why
from ashfall_app.game.api import Done, act, advance, new_save, view
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from tests.economy.small import HOUR
from tests.game.past_opening import past_opening
from tests.story.conftest import made as whole

__all__ = ["whole"]

COOK, OTHER, ROOTS, WOOD = CardId("cook_roots"), CardId("cut_wood"), StoreId("roots"), StoreId("wood")
MIX = MixId("m")
PRICE, STOCK = 3 * ONE, 30 * ONE


@pytest.fixture(scope="module")
def made(whole: Catalogue) -> Catalogue:
    """The real catalogue, with the job and another one open in any stretch."""
    return replace(whole, cards={**whole.cards, **{c: replace(whole.cards[c], when=ALWAYS, needs={}) for c in (COOK, OTHER)}})


def stocked(save: Save) -> Save:
    stores = {**save.economy.stores, ROOTS: put(STOCK, save.economy.time), WOOD: put(0, save.economy.time)}
    return replace(save, economy=replace(save.economy, stores=stores))


@pytest.fixture(scope="module")
def opening(made: Catalogue) -> Save:
    return stocked(new_save(made, 1, 6 * HOUR))


@pytest.fixture(scope="module")
def over(made: Catalogue) -> Save:
    return stocked(past_opening(new_save(made, 1, 6 * HOUR), made))


def did(save: Save, made: Catalogue, action: Action) -> Save:
    got = act(save, made, save.economy.time, action, save.actions)
    assert isinstance(got, Done), got
    return got.save


def later(save: Save, made: Catalogue, seconds: int = 20) -> Save:
    return advance(save, made, save.economy.time + seconds).save


def mixed(save: Save, made: Catalogue, cards: Sequence[CardId]) -> Save:
    parts = tuple(CardShare(c, 10_000 // len(cards)) for c in cards)
    return did(did(save, made, SaveMix(MIX, parts, "m")), made, RunMix(PLAYER, MIX))


def roots(save: Save) -> int:
    return amount_in(save.economy, ROOTS)


def taken(save: Save, made: Catalogue, idle: Save) -> int:
    """Of the roots, against the same time with nothing asked: others gather meanwhile."""
    return roots(later(idle, made)) - roots(later(save, made))


def test_the_kind_is_what_the_sheets_say(made: Catalogue, over: Save) -> None:
    town = Seam().town(over.economy, made, facts_of(over, made, Seam()))
    assert {card.id for card in made.cards.values() if idle_need(town, card)} == {COOK, "rest", "rest_town"}
    # what an hour of hands adds is left out of a job's gains, so nothing but the camp's may come that way
    assert {t.store for rates in made.by_hand.values() for e in rates for t in e.reaches if isinstance(t, StoreTarget)} == {"camp"}
    needs = {need.store for need in made.needs}
    assert not [c.id for c in made.cards.values() if c.standing and c.standing.makes and {s for s, _ in c.standing.makes} <= needs]


def test_in_the_opening_a_tap_takes_the_roots(made: Catalogue, opening: Save) -> None:
    assert roots(opening) - roots(did(opening, made, Send(COOK, ()))) == PRICE


def test_in_the_opening_a_mix_takes_them_too(made: Catalogue, opening: Save) -> None:
    assert taken(mixed(opening, made, (COOK,)), made, opening) > PRICE


def test_past_the_need_a_tap_is_refused_and_no_plus_is_offered(made: Catalogue, over: Save) -> None:
    got = act(over, made, over.economy.time, Send(COOK, ()), over.actions)
    assert not isinstance(got, Done)
    assert (got.why, got.unfelt, got.waits) == (Why.GREYED, "hungry", (Wait.UNFELT,))
    tile = next(c for c in view(over, made).cards if c.card == COOK)
    assert (tile.lacks, tile.one_tap, tile.may_queue, tile.opens_at) == (got, None, False, None)


@pytest.mark.parametrize("starts", [False, True])
def test_an_entry_of_next_takes_nothing(made: Catalogue, over: Save, starts: bool) -> None:
    got = act(over, made, over.economy.time, SetQueue((QueuedTap(COOK, times=2),), starts), over.actions)
    assert not isinstance(got, Done) or taken(got.save, made, over) == 0


def test_a_round_under_way_finishes_and_what_waits_in_next_does_not_start(made: Catalogue, opening: Save) -> None:
    twice = did(did(opening, made, Send(COOK, ())), made, Send(COOK, ()))
    assert roots(opening) - roots(twice) == PRICE and view(twice, made).queue.rows
    never = Atom(Fact.SEEN, "never")
    ended = replace(made, needs=tuple(replace(n, told=replace(n.told, opens=never)) if n.told else n for n in made.needs))
    save = later(twice, ended)
    assert save.economy.cards[COOK].work is None and roots(save) == roots(later(did(opening, made, Send(COOK, ())), ended))
    assert [(e.entry, e.held.unfelt if e.held else None) for e in view(save, ended).queue.rows] == [(save.economy.orders.queue[0], "hungry")]
    assert isinstance(entry := save.economy.orders.queue[0], QueuedTap) and entry.card == COOK


def test_a_rule_takes_nothing(made: Catalogue, opening: Save, over: Save) -> None:
    rule = SetRules(PLAYER, (TapRule(OnStore(ROOTS, True, AmountMark(ONE), AmountMark(ONE)), COOK),))
    assert taken(did(opening, made, rule), made, opening) > 0
    assert taken(did(over, made, rule), made, over) == 0


def test_in_a_mix_the_others_get_its_share_until_the_need_is_on(made: Catalogue, over: Save) -> None:
    both, alone = later(mixed(over, made, (COOK, OTHER)), made), later(mixed(over, made, (OTHER,)), made)
    assert both.economy.stores == alone.economy.stores != later(over, made).economy.stores
    shown = view(both, made)
    assert [p.card for m in shown.mixes if m.id == MIX for p in m.parts if isinstance(p, CardShare)] == [COOK, OTHER] and shown.days[0].running == MIX
    sent = wire_view(shown)
    tile = next(c for c in sent.cards if c.card == COOK).blocked
    assert [(w.card, w.blocked) for w in sent.days[0].line_waits] == [(COOK, tile)] and tile and (tile.unfelt, tile.waits_for) == ("hungry", [Wait.UNFELT])
    on = replace(made, needs=tuple(replace(n, told=replace(n.told, opens=ALWAYS)) if n.told else n for n in made.needs))
    assert roots(later(both, on)) < roots(later(both, made))


def test_a_mix_of_it_alone_leaves_the_hands_idle(made: Catalogue, over: Save) -> None:
    save = later(mixed(over, made, (COOK,)), made)
    day = view(save, made).days[0]
    assert roots(save) >= STOCK and day.idle and day.job is None and day.running == MIX
    assert [(card, why.unfelt) for card, why in day.line_waits] == [(COOK, "hungry")]


def test_a_job_that_gives_something_else_too_runs_as_before(made: Catalogue, over: Save) -> None:
    also = replace(made, cards={**made.cards, COOK: replace(made.cards[COOK], brings={WOOD: ONE})})
    assert roots(over) - roots(did(over, also, Send(COOK, ()))) == PRICE
