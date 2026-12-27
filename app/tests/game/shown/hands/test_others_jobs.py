"""Which jobs are somebody else's (SC24): the player can't be one of the people on it. Those leave Tasks, Next and the number, and one
that waits for the player to start it, to send somebody or to tap how it went keeps what a tap needs, for Town (SC72)."""
import json
from dataclasses import replace
from functools import cache

import pytest

from ashfall_app.design.cards import ByParty
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.effects import StateTarget
from ashfall_app.economy.cardlife.theirs import theirs
from ashfall_app.economy.stages import players_start
from ashfall_app.economy.state import CardState
from ashfall_app.economy.stores import Town
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save, decode
from ashfall_app.game.show.cards import cards
from ashfall_app.game.show.desk import desk
from ashfall_app.game.views.choices import CardView
from ashfall_app.game.work import CardTap, Named
from tests.game.opening.late.stretches import FILE
from tests.game.opening.player import catalogue

PUPILS = ("smoke_walked", "practice_building", "practice_wood", "practice_building_2", "practice_scav", "practice_craft",
          "practice_wayfind", "lesson_smith", "lesson_mine_2")


@cache
def kept() -> tuple[Save, ...]:
    return tuple(decode(json.dumps(json.loads(line)["save"])) for line in FILE.read_text(encoding="utf-8").splitlines())


PARTIES = ("bay", "spear", "seed_ground", "seed_ground_again", "make_lye")
"""Parties of the first act that the player can't be picked for."""


def town_of(save: Save, made: Catalogue) -> Town:
    return desk(save, made, Seam()).at.town


@pytest.mark.parametrize("card", PARTIES)
def test_a_party_that_the_player_cant_be_picked_for_is_somebody_elses(card: str) -> None:
    assert CardId(card) in theirs(town_of(kept()[0], catalogue(True)[0]))


@pytest.mark.parametrize("card", ("clay_hearth", "fight_boar", "walk_steam"))
def test_a_job_that_the_player_can_be_on_is_not(card: str) -> None:
    assert CardId(card) not in theirs(town_of(kept()[0], catalogue(True)[0]))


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


def test_a_job_that_waits_to_be_tapped_is_somebody_elses_too() -> None:
    made = catalogue(True)[0]
    town = with_pupil(made, "practice_wood", "martin")
    untapped = replace(town, economy=replace(town.economy, cards={**town.economy.cards, CardId("practice_wood"): CardState()}))
    assert CardId("practice_wood") in theirs(untapped)


@cache
def shown() -> tuple[CardView, ...]:
    made = catalogue(True)[0]
    return tuple(card for save in kept() for card in cards(desk(save, made, Seam())) if card.theirs is not None)


def test_somebody_elses_job_takes_none_of_the_players_time() -> None:
    assert shown()
    for card in shown():
        assert (card.may_queue, card.queue_as, card.opens_at, card.glows) == (False, None, None, False), card.card


@pytest.mark.xfail(strict=True, reason="no kept save has a job of others that waits: needs a first-act save")
def test_one_that_waits_for_the_player_stands_in_a_group_and_names_people() -> None:
    waiting = [card for card in shown() if card.group is not None]
    assert {card.card for card in waiting} & set(PARTIES)
    assert {kind for card in waiting for kind, _ in card.theirs or ()} == {Named.PERSON}
    assert any(card.most for card in waiting) and any(card.one_tap is CardTap.START for card in waiting)


def test_one_that_waits_for_nothing_of_the_players_asks_for_nothing() -> None:
    for card in shown():
        if card.group is None:
            assert (card.changes, card.one_tap, card.lacks) == ((), None, None), card.card
