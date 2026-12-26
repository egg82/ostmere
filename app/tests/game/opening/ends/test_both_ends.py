"""Both answers of the opening, given and then left alone: the town they come to by themselves is the one that the hand-over's records say, and
it still is after the first dawn. The question is put on the page; everything after it is what a player taps, and time."""
from functools import cache
from typing import Any

import pytest

from ashfall_app.design.evaluate import first
from ashfall_app.design.ids import PLAYER, StateId, StretchId
from ashfall_app.economy.state import CardShare, MixRule, Otherwise
from ashfall_app.engine.core.ids import CardId, MixId
from ashfall_app.game.actions import RunMix, SaveMix, SetRules
from ashfall_app.game.api import advance, new_save, visit
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save, decode, encode
from tests.economy.small import DAY, HOUR
from tests.game.opening import test_handover as handed
from tests.game.opening.ends.test_answer_queues import answered, asked
from tests.game.opening.player import CREW

ANSWERS = {"base": "go", "she_goes": "she_goes"}
RECORDS = ("cart_news", "who walked to the ridge", "season", "lucy", "player", "drying wall", "warm stone", "mix and standing orders",
           "cold, hungry and tired", "night clocks", "woodcutting, gather_wood", "forage", "lay_to_dry", "smoke_catch, smoke_roots",
           "rest, weave_wattle, every one-off")
"""Those that compare with nothing of the recorded plays but the answer, and need no fire lit."""


@cache
def played(play: str) -> tuple[Save, Save]:
    """A moment before the walk is done, and as it is."""
    player = asked(handed.made())
    now = player.save.economy.time
    mine, hers = MixId("mine"), MixId("hers")
    for action in (SaveMix(mine, (CardShare(CardId("gather_wood"), 5_000), CardShare(CardId("forage"), 5_000)), "mine"), RunMix(PLAYER, mine),
                   SaveMix(hers, (CardShare(CardId("n1_forage"), 10_000),), "hers"), SetRules(CREW, (MixRule(Otherwise(), hers),))):
        assert player.do(now, action), player.refused
    end = answered(player, ANSWERS[play]) + 4 * HOUR
    was = advance(player.save, handed.made(), end - 1).save
    return was, advance(was, handed.made(), end).save


@cache
def dawned(play: str) -> Save:
    save = played(play)[1]
    return visit(advance(save, handed.made(), DAY).save, handed.made(), DAY, True).save


@pytest.fixture(scope="module", autouse=True)
def both_played() -> None:
    """Timed apart from the checks: each answer is played once for all of them."""
    for play in ANSWERS:
        played(play)


@pytest.mark.parametrize("play", ANSWERS)
def test_the_opening_ends_at_the_end_of_the_walk_and_not_before(play: str) -> None:
    was, now = played(play)
    assert StateId("cart_news") not in was.story.states or not was.story.states[StateId("cart_news")]
    assert StretchId("i-1") in now.story.opened - was.story.opened


@pytest.mark.parametrize("name", RECORDS)
@pytest.mark.parametrize("play", ANSWERS)
def test_the_town_is_as_the_record_says(play: str, name: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(handed, "pair", played)
    handed.CHECKS[name](play)


@pytest.mark.parametrize("play", ANSWERS)
def test_after_the_first_dawn_nothing_of_the_opening_is_left_over(play: str) -> None:
    save = dawned(play)
    assert save.calendar.dawns == played(play)[1].calendar.dawns + 1 and decode(encode(save)) == save
    assert save.economy.orders.queue == () and all(day.tap is None and not day.bars for day in save.economy.days.values())
    cards = handed.made().cards
    assert not [c for m in save.economy.mixes for c in handed.shares(save, m.id) if cards[CardId(c)].stretch == "i-0"]


def shown(save: Save) -> object:
    """How much of the town's picture is in sight: the first of its views that holds."""
    [town] = [s for s in handed.made().screens if s.kind == "pictures" and s.id == "town"]
    views: Any = town.fields["views"]
    return first(views, facts_of(save, handed.made(), Seam()).holds)


@pytest.mark.parametrize("play", handed.PLAYS)
def test_the_towns_picture_is_no_smaller_once_the_opening_is_over(play: str) -> None:
    """Ruling 526. It grew during the opening, and no later view holds yet."""
    was, now = handed.pair(play)
    assert shown(new_save(handed.made(), 7, 20 * HOUR)) == (480, 288)
    assert [shown(save) for save in (was, now)] == [(576, 352)] * 2
