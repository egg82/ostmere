"""A tap of a line whose stores are all full is refused, and the view says the same. From Next it waits there."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.api.game.convert_work import card
from ashfall_app.api.game.names import Names
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import Do, On, Per
from ashfall_app.design.ids import OPENING, PLAYER
from ashfall_app.design.records import Screen
from ashfall_app.economy.state import QueuedRun
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.game.actions import Refusal, SetQueue, Why
from ashfall_app.game.api import act, view, visit
from ashfall_app.game.save import Save
from ashfall_app.game.work import Matters, Named
from tests.economy.small import HOUR, line, rate
from tests.game.joined import book, start
from tests.game.opening.cut_in.test_line_tapped import after, lacks

SAW, DIG = CardId("saw"), CardId("dig")
TAP = SetQueue((QueuedRun(SAW),), tapped=True)


def made(takes: bool = True) -> Catalogue:
    lines = (replace(made, stretch=OPENING, work_hh=(Case(ALWAYS, Fraction(1)),))
             for made in (line("saw", {"planks": 4}, {"ore": 1} if takes else {}), line("dig", {"stone": 1})))
    base = book(*lines)
    room = rate("room_planks", On.CAP, "planks", 10, Per.STANDING, Do.SET)
    words = Screen("ui-words", "state:cant_now", ALWAYS, {"text": "Not now"})
    return replace(base, effects={**base.effects, room.id: room}, stores=base.stores | {StoreId("planks")},
                   screens=(Screen("pages", "town", ALWAYS, {"name": "the town"}), words))


def there(catalogue: Catalogue, planks: int, ore: int = 500) -> Save:
    """An hour on, in which the town saws a plank and a third."""
    return visit(start(catalogue, ore=ore, planks=planks), catalogue, HOUR, True).save


def test_a_tap_at_a_full_store_is_refused_and_the_card_says_so() -> None:
    catalogue = made()
    save = there(catalogue, 10)
    got = act(save, catalogue, HOUR, TAP, save.actions)
    assert got == Refusal(Why.GREYED, card=SAW) == lacks(save, catalogue, SAW)


def test_the_wire_says_that_it_cannot_go_now() -> None:
    catalogue = made()
    seen = view(there(catalogue, 10), catalogue)
    names = Names(replace(seen, names={**seen.names, **{(Named.CARD, c): c for c in (SAW, DIG)}, (Named.STORE, "ore"): "ore", (Named.STORE, "planks"): "planks"}))
    blocked = {c.card: card(names, c).blocked for c in seen.cards if c.card in (SAW, DIG)}
    assert (said := blocked[SAW]) and (said.reason, said.short) == ("Not now", []) and blocked[DIG] is None


@pytest.mark.parametrize(("planks", "takes", "waits"), [(10, True, True), (7, True, False), (10, False, False)])
def test_the_wire_says_which_waits_for_room(planks: int, takes: bool, waits: bool) -> None:
    catalogue = made(takes)
    seen = view(there(catalogue, planks), catalogue)
    names = Names(replace(seen, names={**seen.names, **{(Named.CARD, c): c for c in (SAW, DIG)}, (Named.STORE, "ore"): "ore", (Named.STORE, "planks"): "planks"}))
    assert {c.card: card(names, c).no_room for c in seen.cards if c.card in (SAW, DIG)} == {SAW: waits, DIG: False}


@pytest.mark.parametrize(("planks", "takes"), [(7, True), (10, False)])
def test_one_with_room_for_a_whole_thing_or_that_takes_nothing_has_the_hands(planks: int, takes: bool) -> None:
    catalogue = made(takes)
    save = there(catalogue, planks)
    assert lacks(save, catalogue, SAW) is None and after(save, catalogue, TAP).economy.days[PLAYER].tap == SAW


def test_from_next_it_waits_and_the_one_behind_it_goes() -> None:
    catalogue = made()
    save = after(there(catalogue, 10), catalogue, SetQueue((QueuedRun(SAW), QueuedRun(DIG))))
    assert save.economy.days[PLAYER].tap == DIG and save.economy.orders.queue == (QueuedRun(SAW), QueuedRun(DIG))


def test_a_line_short_of_what_it_takes_is_refused_and_says_of_what() -> None:
    catalogue = made()
    save = there(catalogue, 1, ore=0)
    seen = next(c for c in view(save, catalogue).cards if c.card == SAW)
    assert seen.lacks and (seen.lacks.why, [store for store, _ in seen.lacks.short], seen.matters) == (Why.SHORT, ["ore"], Matters.SHORT)
    assert act(save, catalogue, HOUR, TAP, save.actions) == seen.lacks
