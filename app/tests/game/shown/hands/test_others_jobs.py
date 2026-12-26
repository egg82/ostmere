"""Which jobs are somebody else's (SC24, ruling 704): everybody the card's `crew` names now is somebody other than the player, and
it asks nothing of the player. Those leave Tasks, Next and the number. Held over every card, in every kept save and in random ones."""
import json
from collections.abc import Iterator
from dataclasses import replace
from functools import cache

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.cards import ByParty
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.effects import StateTarget
from ashfall_app.economy.cardlife.theirs import theirs
from ashfall_app.economy.stages import players_start, taps
from ashfall_app.economy.state import CardState
from ashfall_app.economy.stores import Town
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import view
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save, decode
from ashfall_app.game.show.cards import cards
from ashfall_app.game.show.desk import desk
from tests.game.opening.late.stretches import FILE
from tests.game.opening.player import catalogue
from tests.game.shown.random_saves import random_save
from tests.story.conftest import made

__all__ = ["made"]

PUPILS = ("smoke_walked", "practice_building", "practice_wood", "practice_building_2", "practice_scav", "practice_craft",
          "practice_wayfind", "lesson_smith", "lesson_mine_2")


@cache
def kept() -> tuple[Save, ...]:
    return tuple(decode(json.dumps(json.loads(line)["save"])) for line in FILE.read_text(encoding="utf-8").splitlines())


def asking(town: Town) -> Iterator[CardId]:
    """The cards that ask something of the player, whoever does them. A round that a crew takes up again by itself doesn't."""
    for card in town.plan.catalogue.cards.values():
        state = town.economy.cards.get(card.id)
        sent = card.standing is None and taps(card, town.facts)
        settable = card.stages is not None and any(case.value for s in card.settings for case in s.values)
        if isinstance(card.doer, ByParty) or sent or settable or state is not None and state.trip is not None:
            yield card.id


def held(saves: tuple[Save, ...], made: Catalogue) -> tuple[set[CardId], set[CardId]]:
    towns = [desk(save, made, Seam()).at.town for save in saves]
    return {c for town in towns for c in set(theirs(town)) & set(asking(town))}, {c for town in towns for c in theirs(town)}


def test_no_kept_save_takes_a_job_that_asks_from_tasks() -> None:
    wrong, others = held(kept(), catalogue()[0])
    assert wrong == set() and others


@pytest.mark.parametrize("seed", range(20))
def test_no_random_save_takes_a_job_that_asks_from_tasks(made: Catalogue, seed: int) -> None:
    assert held((random_save(made, seed, seed % 2 == 1),), made)[0] == set()


def with_pupil(made: Catalogue, card: str, value: str) -> Town:
    doer = made.cards[CardId(card)].doer
    assert not isinstance(doer, ByParty) and isinstance(doer.crew, StateTarget)
    save = kept()[-1]
    started = replace(save.economy, cards={**save.economy.cards, CardId(card): CardState(tapped=players_start(made.cards[CardId(card)]))})
    save = replace(save, economy=started, story=replace(save.story, states={**save.story.states, doer.crew.state: value}))
    return desk(save, made, Seam()).at.town


@pytest.mark.parametrize("card", PUPILS)
def test_a_pupils_job_leaves_tasks_and_the_players_own_stays(card: str) -> None:
    made = catalogue(True)[0]
    assert CardId(card) in theirs(with_pupil(made, card, "martin"))
    assert CardId(card) not in theirs(with_pupil(made, card, "me" if made.cards[CardId(card)].lesson else "player"))
    if made.cards[CardId(card)].left is not None:
        assert CardId(card) in theirs(with_pupil(made, card, "left"))


def test_another_job_is_sent_as_theirs_and_asks_for_nothing(made: Catalogue) -> None:
    seen = 0
    for save in kept():
        got = wire_view(view(save, catalogue()[0]))
        for card in got.cards:
            if card.theirs is None:
                continue
            seen += 1
            assert (card.group, card.changes, card.may_queue, card.queue_as, card.opens_at, card.one_tap, card.glows) == (
                None, [], False, None, None, None, False), card.card
    assert seen


def test_somebody_elses_job_says_nothing_of_why_the_player_couldnt_start_it() -> None:
    made = catalogue(True)[0]
    shown = [card for save in kept() for card in cards(desk(save, made, Seam())) if card.theirs is not None]
    assert shown and [card.card for card in shown if card.lacks is not None] == []
