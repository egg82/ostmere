"""What the page offers for Next and for a rule is what the server takes, both ways, over every card of the sheets (SC75)."""
from dataclasses import replace

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.ids import OPENING, PLAYER

from ashfall_app.economy.state import AmountMark, OnStore, QueuedRun, QueuedTap, TapRule
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.game.actions import Refusal, SetQueue, SetRules
from ashfall_app.game.api import new_save, view
from ashfall_app.game.save import Save
from ashfall_app.game.sharing.asked import queue_asked, rules_asked
from ashfall_app.game.show.desk import desk
from ashfall_app.game.work import Queueing
from ashfall_app.game.known import Seam
from tests.economy.small import HOUR
from tests.game.past_opening import past_opening
from tests.story.conftest import made as whole

__all__ = ["whole"]
WHEN = OnStore(StoreId("clay"), True, AmountMark(2), AmountMark(1))


@pytest.fixture(scope="module")
def made(whole: Catalogue) -> Catalogue:
    """The real catalogue with every card and every need open."""
    needs = tuple(replace(need, told=need.told and replace(need.told, opens=ALWAYS)) for need in whole.needs)
    return replace(whole, needs=needs, cards={c: replace(card, when=ALWAYS, needs={}) for c, card in whole.cards.items()})


@pytest.fixture(scope="module")
def offered(made: Catalogue) -> tuple[Save, dict[CardId, Queueing | None]]:
    save = past_opening(new_save(made, 1, 6 * HOUR), made)
    return save, {c.card: c.queue_as for c in view(save, made).cards}


def test_a_job_is_offered_if_and_only_if_next_and_a_rule_take_it(offered: tuple[Save, dict[CardId, Queueing | None]], made: Catalogue) -> None:
    save, cards = offered
    town = desk(save, made, Seam()).at.town
    later = {c for c, kind in cards.items() if kind and made.cards[c].stretch != OPENING}
    assert len(later) > 50 and {made.cards[c].stages is None for c in later} == {True, False} and None in cards.values()
    trips = {c.card for c in view(save, made).cards if c.queue_as is None and c.may_queue}   # the player's own, which no rule takes (SC81)
    wrong = list[object]()
    for card, kind in cards.items():
        entries = {Queueing.TAP: QueuedTap(card), Queueing.RUN: QueuedRun(card)}
        for of, entry in entries.items():
            if isinstance(queue_asked(made, town, SetQueue((entry,))), Refusal) is (kind is of or (kind, of) == (Queueing.LOAD, Queueing.TAP) or of is Queueing.TAP and card in trips):
                wrong.append((card, kind, of))
        if isinstance(rules_asked(town, SetRules(PLAYER, (TapRule(WHEN, card),))), Refusal) is (kind is not None):
            wrong.append((card, kind, "rule"))
    assert not wrong


def test_what_meets_a_need_is_offered_too(offered: tuple[Save, dict[CardId, Queueing | None]], made: Catalogue) -> None:
    save, cards = offered
    needs = [need for need in view(save, made).rule_needs if need.cards]
    assert needs and all(cards[c] for need in needs for c in need.cards)
