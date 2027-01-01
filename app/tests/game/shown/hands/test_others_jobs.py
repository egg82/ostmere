"""Which jobs are somebody else's (SC24): the player can't be one of the people on it. Those leave Tasks, Next and the number, and one
that waits for the player to start it, to send somebody or to tap how it went keeps what a tap needs, for Town (SC72)."""
import json
from dataclasses import replace
from functools import cache

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.ids import BeatId, PersonId, StateId, StretchId
from ashfall_app.economy.cardlife.theirs import theirs
from ashfall_app.economy.stores import Town, put
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.actions import Refusal, Send
from ashfall_app.game.api import act, advance, view
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save, decode
from ashfall_app.game.show.desk import desk
from ashfall_app.game.show.seen import card_looks
from ashfall_app.story.state import Since
from ashfall_app.game.work import CardChange, CardTap
from tests.game.opening.late.stretches import FILE
from tests.game.opening.test_handover import PLAYS, pair
from tests.game.opening.player import catalogue

@cache
def kept() -> tuple[Save, ...]:
    return tuple(decode(json.dumps(json.loads(line)["save"])) for line in FILE.read_text(encoding="utf-8").splitlines())


def town_of(save: Save, made: Catalogue) -> Town:
    return desk(save, made, Seam()).at.town


@pytest.mark.parametrize("card", ("clay_hearth", "fight_boar", "walk_steam"))
def test_a_job_that_the_player_can_be_on_is_not(card: str) -> None:
    assert CardId(card) not in theirs(town_of(kept()[0], catalogue(True)[0]))


def with_state(made: Catalogue, state: str, value: str) -> Town:
    save = kept()[-1]
    save = replace(save, story=replace(save.story, states={**save.story.states, StateId(state): value}))
    return desk(save, made, Seam()).at.town


@pytest.mark.parametrize("value", ("davy", "player"))
def test_a_job_whose_crew_can_still_be_changed_to_the_player_stays_the_players(value: str) -> None:
    assert CardId("into_gallery") not in theirs(with_state(catalogue(True)[0], "second_way", value))


def with_lye() -> Save:
    """The lye could be made, by a woman the player has met."""
    save = pair(PLAYS[0])[1]
    states = {**save.story.states, StateId("mary_is"): "town"}
    looked = replace(save.page.looked, people=save.page.looked.people | {PersonId("mary")})
    seen = {**save.story.seen, BeatId("SL15"): Since(0, 0)}
    opened = save.story.opened | {StretchId("i-2"), StretchId("i-3")}
    days = {who: replace(day, rules=(), on=(), and_on=(), made=()) for who, day in save.economy.days.items()}   # main's, one on a store with no name
    return replace(save, economy=replace(save.economy, days=days), story=replace(save.story, states=states, seen=seen, opened=opened), page=replace(save.page, looked=looked))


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
