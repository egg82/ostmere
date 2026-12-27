"""SC24: an everyday job is new until the player has tapped it, opened it or put it in a mix, Next or a rule."""
from dataclasses import replace

import pytest

from ashfall_app.api.game import requests as r
from ashfall_app.api.game.asked import seen
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.hands.times import TIMES, WORKED
from ashfall_app.economy.state import CardShare, QueuedRun
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.game.actions import SaveMix, SetQueue
from ashfall_app.game.api import look, view, visit
from ashfall_app.game.page import CardLook, Look
from ashfall_app.game.save import Save, decode, encode
from ashfall_app.game.work import CardChange, CardGroup
from tests.economy.small import HOUR
from tests.game.test_start_share import did, offered
from tests.story.conftest import made

__all__ = ["made", "offered"]

JOB, SNARES = CardId("cut_poles"), CardId("walk_snares")


@pytest.fixture(scope="module")
def stood(offered: Save, made: Catalogue) -> Save:
    """The town some days past its opening, opened again."""
    return visit(offered, made, offered.economy.time, True).save


def new(save: Save, made: Catalogue, card: CardId = JOB) -> bool:
    [shown] = [c for c in view(save, made).cards if c.card == card]
    assert shown.group is CardGroup.EVERY_DAY
    return CardChange.FIRST_SHOWN in shown.changes


def looked(save: Save, made: Catalogue, what: Look) -> Save:
    return look(save, made, save.economy.time, what, frozenset())


def test_a_job_that_nothing_was_done_with_is_new(stood: Save, made: Catalogue) -> None:
    assert new(stood, made)


def test_looking_at_the_page_does_not_end_it_nor_a_reload(stood: Save, made: Catalogue) -> None:
    seen = looked(stood, made, Look(cards={JOB: CardLook(0, {}, True)}))
    assert JOB in seen.page.looked.cards
    assert new(seen, made)
    again = decode(encode(seen))
    assert new(visit(again, made, again.economy.time + HOUR, True).save, made)


def test_opening_it_ends_it_for_good(stood: Save, made: Catalogue) -> None:
    opened = looked(stood, made, Look(used=frozenset({JOB})))
    assert not new(opened, made)
    assert not new(looked(opened, made, Look()), made)
    assert not new(decode(encode(opened)), made)


@pytest.mark.parametrize("action", [
    SetQueue((QueuedRun(SNARES),), True), SetQueue((QueuedRun(JOB),)), SaveMix(MixId("mine"), (CardShare(JOB, 5_000),), "a")], ids=["tap", "next", "mix"])
def test_a_tap_next_and_a_mix_end_it(action: SetQueue | SaveMix, stood: Save, made: Catalogue) -> None:
    job = SNARES if isinstance(action, SetQueue) and action.tapped else JOB
    assert new(stood, made, job)
    assert not new(did(stood, made, action), made, job)


def old(save: Save, **economy: object) -> Save:
    """As a save from before what was used was kept: nothing says so but what stands in it."""
    page = replace(save.page, looked=replace(save.page.looked, used=frozenset[CardId]()), had_used=False)
    return replace(save, page=page, economy=replace(save.economy, **economy))


def test_in_an_old_save_a_job_done_by_hand_is_not_new(stood: Save, made: Catalogue) -> None:
    save = old(stood, tallies={**stood.economy.tallies, WORKED + JOB + TIMES: 1})
    assert not new(visit(save, made, save.economy.time, True).save, made)


def test_in_an_old_save_a_job_in_a_mix_is_not_new(stood: Save, made: Catalogue) -> None:
    held = old(did(stood, made, SaveMix(MixId("mine"), (CardShare(JOB, 5_000),), "a")))
    assert not new(visit(held, made, held.economy.time, True).save, made)


def test_in_an_old_save_a_job_nothing_was_done_with_is_new_once_more(stood: Save, made: Catalogue) -> None:
    save = old(stood)
    assert new(visit(save, made, save.economy.time, True).save, made)


def test_the_page_says_what_was_used_and_only_the_sheets_cards_are_kept(made: Catalogue) -> None:
    sent = r.LookRequest(card_ids=[], question_ids=[], page_ids=[], note_ids=[], other_ids=[], used_ids=[JOB, "nowhere"])
    assert seen(sent, made).look.used == {JOB}
