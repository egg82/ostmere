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
from ashfall_app.design.ids import PLAYER, BeatId, PersonId, StateId, StretchId
from ashfall_app.economy.cardlife.theirs import theirs, waits_for_player
from ashfall_app.economy.stages import players_start
from ashfall_app.economy.state import CardState, Trip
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


@pytest.mark.parametrize("card", PUPILS)
def test_a_pupils_job_leaves_tasks_and_the_players_own_stays(card: str) -> None:
    made = catalogue(True)[0]
    assert CardId(card) in theirs(with_pupil(made, card, "martin"))
    assert CardId(card) not in theirs(with_pupil(made, card, "me" if made.cards[CardId(card)].lesson else "player"))
    if made.cards[CardId(card)].left is not None:
        assert CardId(card) in theirs(with_pupil(made, card, "left"))


@pytest.mark.parametrize("value", ("davy", "player"))
def test_a_job_whose_crew_can_still_be_changed_to_the_player_stays_the_players(value: str) -> None:
    assert CardId("into_gallery") not in theirs(with_state(catalogue(True)[0], "second_way", value))


def test_one_whose_crew_is_fixed_goes_by_who_it_is() -> None:
    made = catalogue(True)[0]
    assert CardId("push_gallery") in theirs(with_state(made, "second_is", "davy"))
    assert CardId("push_gallery") not in theirs(with_state(made, "second_is", "player"))


@pytest.mark.parametrize("card,walk", (("city_day", "city_walk"), ("street_day", "street_walk"), ("street_back", "street_walk"),
                                       ("gate_day", "gate_walk"), ("wasp_cure", "city_walk")))
def test_a_walks_job_is_the_players_only_where_the_player_is_on_the_walk(card: str, walk: str) -> None:
    made = catalogue(True)[0]

    def walked(*people: str) -> Town:
        town = town_of(kept()[-1], made)
        trip = Trip(tuple(PersonId(p) for p in people), (), 0, 1, {})
        cards = {**town.economy.cards, CardId(walk): CardState(stage=1, last_trip=trip)}
        return replace(town, economy=replace(town.economy, cards=cards))

    assert CardId(card) not in theirs(walked(PLAYER, "lewis"))
    assert theirs(walked("lewis", "hugh"))[CardId(card)] == ((None, ("lewis", "hugh")),)


@pytest.mark.parametrize("card", ("causeway_works", "crews_off", "night_orders", "stand_board", "birth", "first_light"))
def test_what_only_holds_a_setting_and_what_nobody_starts_never_waits_for_the_player(card: str) -> None:
    town = town_of(kept()[-1], catalogue(True)[0])
    assert not waits_for_player(town, town.plan.catalogue.cards[CardId(card)])


def test_birth_is_somebody_elses() -> None:
    assert CardId("birth") in theirs(town_of(kept()[-1], catalogue(True)[0]))


@pytest.mark.parametrize("card,state", (("near_walk", "went_near"), ("far_walk", "went_far"), ("door_fight", "lives_up")))
def test_a_night_job_that_others_go_on_is_theirs(card: str, state: str) -> None:
    assert CardId(card) in theirs(with_state(catalogue(True)[0], state, "davy"))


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


BY_ITSELF: dict[str, dict[str, str | bool]] = {
    "bay": {},
    "spear": {"spear_iron": "blade", "martin_is": "town"},
    "seed_ground": {"o_mary": "stone", "mary_is": "town"},
    "seed_ground_again": {"mary_moved": True, "mary_is": "town"},
}
"""Parties with no `waits`: no answer is owed and no tap starts them."""


@pytest.mark.parametrize("card", BY_ITSELF)
def test_one_that_goes_by_itself_never_waits_for_the_player(card: str) -> None:
    made = catalogue(True)[0]
    save = with_bay(made)
    states = {**save.story.states, **{StateId(s): v for s, v in BY_ITSELF[card].items()}}
    save = replace(save, story=replace(save.story, states=states, opened=save.story.opened | {made.cards[CardId(card)].stretch}))
    town = town_of(save, made)
    assert not waits_for_player(town, made.cards[CardId(card)])
    seen = view(save, made)
    assert card in {c.card for c in seen.cards} and card not in seen.others_jobs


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
