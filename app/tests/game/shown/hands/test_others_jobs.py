"""Which jobs are somebody else's (SC24): the player can't be one of the people on it. Those leave Tasks, Next and the number, and one
that waits for the player to start it, to send somebody or to tap how it went keeps what a tap needs, for Town (SC72)."""
import json
from dataclasses import replace
from functools import cache

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.cards import ByParty
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.effects import StateTarget
from ashfall_app.design.ids import BeatId, PersonId, StateId, StretchId
from ashfall_app.economy.cardlife.theirs import theirs
from ashfall_app.economy.stages import players_start
from ashfall_app.economy.state import CardState
from ashfall_app.economy.stores import Town, put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.actions import Refusal, Send, Why
from ashfall_app.game.api import act, advance, view
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save, decode
from ashfall_app.game.show.cards import cards
from ashfall_app.game.show.desk import desk
from ashfall_app.game.show.seen import card_looks
from ashfall_app.story.state import Since
from ashfall_app.game.views.choices import CardView
from ashfall_app.game.work import CardChange, CardTap
from tests.game.opening.late.stretches import FILE
from tests.game.opening.test_handover import PLAYS, pair
from tests.game.opening.player import catalogue

@cache
def kept() -> tuple[Save, ...]:
    return tuple(decode(json.dumps(json.loads(line)["save"])) for line in FILE.read_text(encoding="utf-8").splitlines())


def with_state(made: Catalogue, state: str, value: str) -> Town:
    save = kept()[-1]
    save = replace(save, story=replace(save.story, states={**save.story.states, StateId(state): value}))
    return desk(save, made, Seam()).at.town


def with_pupil(made: Catalogue, card: str, value: str) -> Town:
    doer = made.cards[CardId(card)].doer
    assert not isinstance(doer, ByParty) and isinstance(doer.crew, StateTarget)
    save = kept()[-1]
    started = replace(save.economy, cards={**save.economy.cards, CardId(card): CardState(tapped=players_start(made.cards[CardId(card)]))})
    save = replace(save, economy=started, story=replace(save.story, states={**save.story.states, doer.crew.state: value}))
    return desk(save, made, Seam()).at.town


@pytest.mark.parametrize("value", ("davy", "player"))
def test_a_job_whose_crew_can_still_be_changed_to_the_player_stays_the_players(value: str) -> None:
    assert CardId("into_gallery") not in theirs(with_state(catalogue(True)[0], "second_way", value))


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


def with_bay(made: Catalogue) -> Save:
    """The bay waits to be walked, by a man the player has met."""
    save = pair(PLAYS[0])[1]
    states = {**save.story.states, StateId("martin_sleeps"): "bay", StateId("martin_is"): "town"}
    looked = replace(save.page.looked, people=save.page.looked.people | {PersonId("martin")})
    return replace(save, story=replace(save.story, states=states), page=replace(save.page, looked=looked))


def with_stores(save: Save, made: Catalogue) -> Save:
    """All that the bay takes is there."""
    held = {StoreId(x): put(99 * QUANTITY_SCALE, save.economy.time) for x in made.cards[CardId("bay")].inputs[0].value}
    return replace(save, economy=replace(save.economy, stores=dict(sorted({**save.economy.stores, **held}.items()))))


def with_lye() -> Save:
    """The lye could be made, by a woman the player has met."""
    save = pair(PLAYS[0])[1]
    states = {**save.story.states, StateId("mary_is"): "town"}
    looked = replace(save.page.looked, people=save.page.looked.people | {PersonId("mary")})
    seen = {**save.story.seen, BeatId("SL15"): Since(0, 0)}
    opened = save.story.opened | {StretchId("i-2"), StretchId("i-3")}
    return replace(save, story=replace(save.story, states=states, seen=seen, opened=opened), page=replace(save.page, looked=looked))


def test_one_that_waits_for_the_player_is_on_towns_list_until_it_is_begun() -> None:
    """The lye takes their ash with no answer behind it: it waits for the tap, which picks nobody."""
    made = catalogue(True)[0]
    save = with_lye()
    held = {StoreId("pale_ash"): put(99 * QUANTITY_SCALE, save.economy.time)}
    save = replace(save, economy=replace(save.economy, stores=dict(sorted({**save.economy.stores, **held}.items()))))
    seen = view(advance(save, made, save.economy.time).save, made)
    (lye,) = (c for c in seen.cards if c.card == "make_lye")
    assert "make_lye" in seen.others_jobs and wire_view(seen).others_jobs == list(seen.others_jobs)
    assert (lye.may_queue, lye.changes, lye.one_tap) == (False, (CardChange.FIRST_SHOWN,), CardTap.START)
    looks = card_looks(save, made, (CardId("make_lye"),))
    save = replace(save, page=replace(save.page, looked=replace(save.page.looked, cards={**save.page.looked.cards, **looks})))
    assert [c.changes for c in view(save, made).cards if c.card == "make_lye"] == [()]
    tapped = act(save, made, save.economy.time, Send(lye.card, ()), seen.actions)
    assert not isinstance(tapped, Refusal), tapped
    begun = view(advance(tapped.save, made, save.economy.time).save, made)
    assert "make_lye" not in begun.others_jobs
    assert {p.person for p in begun.people if p.card == "make_lye"} == {"mary"}


def test_one_that_waits_for_nothing_of_the_players_asks_for_nothing() -> None:
    for card in shown():
        if card.group is None:
            assert (card.changes, card.one_tap, card.lacks) == ((), None, None), card.card


def test_the_bay_goes_once_the_stores_can_pay_and_stands_on_the_row_of_who_walks_it() -> None:
    """It sends its man by itself (EN43): short, a send is refused and nothing of Town asks; paid, the next visit has him out."""
    made = catalogue(True)[0]
    save = with_bay(made)
    seen = view(save, made)
    (bay,) = (c for c in seen.cards if c.card == "bay")
    who = tuple(PersonId(p) for _, p in bay.theirs or ())
    assert (bay.group, bay.changes, bay.one_tap) == (None, (), None) and "bay" not in seen.others_jobs
    short = act(save, made, save.economy.time, Send(bay.card, (PersonId("martin"),)), seen.actions)
    assert isinstance(short, Refusal) and short.why is Why.SHORT, short
    assert [(p.person, p.short_jobs) for p in seen.people if p.short_jobs] == [("martin", ("bay",))]
    paid = view(advance(with_stores(save, made), made, save.economy.time).save, made)
    assert "bay" not in paid.others_jobs and not any(p.short_jobs for p in paid.people)
    assert {p.person for p in paid.people if p.card == "bay"} == {"martin"}
    assert who in ((), ("martin",))
