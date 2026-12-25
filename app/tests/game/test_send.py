"""EN38, EN41 to EN43 and SC27: a party is sent, named for the next trip, and taken off, and why it can't be."""
from dataclasses import replace
from typing import Any

import pytest

from ashfall_app.design.cards import ByCrew, Card, Outcome
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Not
from ashfall_app.design.ids import OutcomeId, PersonId, StateId
from ashfall_app.design.records import Screen
from ashfall_app.economy.cards import state_of
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import Refusal, Send, Why
from ashfall_app.game.api import act, advance, party, view
from ashfall_app.game.save import Save
from ashfall_app.game.views.choices import Party
from ashfall_app.game.work import CardTap, Named
from tests.economy.cardlife.test_parties import A, B, C, walk
from tests.economy.small import DAY, HOUR
from tests.game.joined import book, start
from tests.story import small as story
from tests.story.small import line

WALK, OTHER = CardId("walk"), CardId("other")
NEVER = Not(ALWAYS)
WORDS = ("item:ore", "item:fat", "label:cant_now", "state:need_more_people", "person:player", "state:not_in_town")


def made(first: Card | None = None, *more: Card) -> Catalogue:
    """A walk of a day for one or two people that goes again by itself and brings two fat, and another walk."""
    got = book(first or walk(stages=None, brings={StoreId("fat"): 2}), *(more or (walk("other"),)), states=(story.state("ready"),))
    words = tuple(Screen("ui-words", w, ALWAYS, {"kind": w.partition(":")[0], "text": "{n} more" if "more" in w else w}) for w in WORDS)
    town = Screen("pages", "town", ALWAYS, {"name": "the town"})
    lines = {f"card:{c}": (line(f"name_{c}", f"card:{c}"),) for c in got.cards}
    return replace(got, people={**got.people, **{p: (Case[bool](ALWAYS, True),) for p in (A, B, C)}}, screens=(*got.screens, town, *words),
                   lines={**got.lines, **lines})


def sent(save: Save, game: Catalogue, *people: PersonId, card: CardId = WALK) -> Save:
    got = act(save, game, save.economy.time, Send(card, people), save.actions)
    assert not isinstance(got, Refusal), got
    return got.save


def why(save: Save, game: Catalogue, *people: PersonId, card: CardId = WALK) -> Refusal:
    got = act(save, game, save.economy.time, Send(card, people), save.actions)
    assert isinstance(got, Refusal), got
    return got


def out(save: Save, card: CardId = WALK) -> tuple[PersonId, ...]:
    trip = state_of(save.economy, card).trip
    return trip.people if trip else ()


def tap(save: Save, game: Catalogue) -> CardTap | None:
    return next(c.one_tap for c in view(save, game).cards if c.card == WALK)


def test_a_party_leaves_at_the_tap_and_goes_again_until_it_is_taken_off() -> None:
    game = made()
    save = sent(start(game), game, A)
    assert out(save) == (A,) and tap(save, game) is CardTap.STOP
    third = advance(save, game, 2 * DAY + HOUR).save
    assert out(third) == (A,) and state_of(third.economy, WALK).stage == 2
    off = sent(third, game)
    assert out(off) == (A,) and tap(off, game) is None and why(off, game).why is Why.GONE
    home = advance(off, game, 4 * DAY).save
    assert out(home) == () and state_of(home.economy, WALK).stage == 3


def test_names_on_a_card_that_is_out_go_from_the_next_trip_on() -> None:
    game = made()
    save = sent(sent(start(game), game, A), game, A, B)
    assert out(save) == (A,)
    assert out(advance(save, game, DAY + HOUR).save) == (A, B)


def test_names_for_the_next_trip_are_refused_for_somebody_on_another_job() -> None:
    game = made()
    save = sent(sent(start(game), game, A), game, B, card=OTHER)
    assert why(save, game, A, B) == Refusal(Why.BUSY, people=((B, OTHER),))


def test_a_card_that_goes_once_takes_no_names_and_no_stop_while_it_is_out() -> None:
    game = made()
    save = sent(start(game), game, B, card=OTHER)
    assert [why(save, game, *people, card=OTHER).why for people in ((), (A,), (B,))] == [Why.GONE] * 3


def test_a_card_that_nobody_has_to_be_named_for_starts_with_a_tap() -> None:
    game = made(walk(least=0))
    save = start(game)
    assert out(save) == () and tap(save, game) is CardTap.START
    gone = sent(save, game)
    assert state_of(gone.economy, WALK).trip and out(gone) == ()


def test_a_card_that_sends_its_own_cant_be_stopped_yet() -> None:
    game = made(walk(stages=None, waits=NEVER, empty=(A,)))
    save = advance(start(game), game, HOUR).save
    assert out(save) == (A,) and tap(save, game) is None and why(save, game).why is Why.NOT_BUILT


@pytest.mark.xfail(strict=True, reason="WR2-1")
def test_a_card_that_sends_its_own_offers_a_stop() -> None:
    """EN38."""
    game = made(walk(stages=None, waits=NEVER, empty=(A,)))
    save = advance(start(game), game, HOUR).save
    assert out(save) == (A,) and tap(save, game) is not None


@pytest.mark.parametrize(("change", "people", "reason"), [
    ({}, (), Why.PARTY_SIZE), ({}, (A, B, C), Why.PARTY_SIZE), ({}, (A, A), Why.BAD_SHAPE), ({}, (PersonId("nobody"),), Why.NOT_OFFERED),
    ({"inputs": {"ore": 5}}, (A,), Why.SHORT), ({"needs": {1: Atom(Fact.STATE, "ready")}}, (A,), Why.GREYED),
    ({"at_dawn": True}, (A,), Why.NOT_BUILT)])
def test_sending_is_refused_for_the_reason_the_board_gives(change: dict[str, Any], people: tuple[PersonId, ...], reason: Why) -> None:
    game = made(walk(**change))
    save = start(game)
    got, said = why(save, game, *people), party(save, game, WALK, people)
    assert got.why is reason and (said.refusal if isinstance(said, Party) else said) == got
    assert reason is not Why.SHORT or got.short == ((StoreId("ore"), units(5)),)


def test_somebody_never_sent_who_isnt_there_is_not_named_and_somebody_who_was_is() -> None:
    game = made()
    away = replace(game, people={p: cases for p, cases in game.people.items() if p != B})
    assert why(start(away), away, A, B) == Refusal(Why.PARTY_SIZE)
    said = party(start(away), away, WALK, (A, B))
    assert isinstance(said, Party) and said.refusal and said.names[Named.KEEPS, "party_size"] == "1 more"
    save = sent(start(game), game, B, card=OTHER)
    home = advance(save, game, DAY + HOUR).save
    assert why(home, away, B) == Refusal(Why.GONE, people=((B, StateId("gone")),))
    known = party(home, away, WALK, (B,))
    assert isinstance(known, Party) and known.names[Named.KEEPS, "gone"] == "state:not_in_town"


def test_a_refusals_people_and_jobs_have_their_names_in_the_view() -> None:
    game = made()
    save = sent(start(game), game, B, card=OTHER)
    names = view(save, game, why(save, game, B)).names
    assert names[Named.PERSON, B] and names[Named.KEEPS, OTHER] == "name_other"


def test_a_crews_card_with_outcomes_is_still_not_built() -> None:
    game = made(walk(doer=ByCrew(None), outcomes=(Outcome(OutcomeId("won"), ALWAYS, (), {}),)))
    assert why(start(game), game).why is Why.NOT_BUILT
