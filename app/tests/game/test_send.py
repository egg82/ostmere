"""EN38, EN41 to EN43 and SC27: a party is sent, named for the next trip, and taken off, and why it can't be."""
from dataclasses import replace
from fractions import Fraction
from typing import Any

import pytest

from ashfall_app.design.cards import ByCrew, Card, Outcome
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Atom, Case, Fact, Not
from ashfall_app.design.ids import EffectId, OutcomeId, PersonId, StateId
from ashfall_app.design.records import Screen
from ashfall_app.economy.cards import state_of
from ashfall_app.economy.state import Hurt
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.units import units
from ashfall_app.game.actions import Refusal, Send, Why
from ashfall_app.game.api import act, advance, party, view
from ashfall_app.game.save import Save, decode, encode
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


def own(**more: Any) -> Catalogue:
    """A walk that sends its own person, A, with nothing from the player."""
    return made(walk(stages=None, waits=NEVER, empty=(A,), brings={StoreId("fat"): 2}, **more))


def reloaded(save: Save) -> Save:
    return decode(encode(save))


def hurt(save: Save, who: PersonId, until: int) -> Save:
    case = Hurt(who, EffectId("cut"), save.economy.time, until, until)
    return replace(save, economy=replace(save.economy, hurts=(case,)))


@pytest.mark.parametrize("after", [HOUR, DAY // 2], ids=["at once", "half way"])
def test_a_card_that_sends_its_own_is_stopped_and_the_trip_under_way_ends(after: int) -> None:
    """EN38."""
    game = own()
    save = advance(start(game), game, after).save
    assert out(save) == (A,) and tap(save, game) is CardTap.STOP
    off = sent(save, game)
    assert out(off) == (A,) and tap(off, game) is CardTap.START
    home = advance(off, game, DAY + HOUR).save
    assert out(home) == () and state_of(home.economy, WALK).stage == 1
    later = advance(reloaded(home), game, 4 * DAY).save
    assert out(later) == () and state_of(later.economy, WALK).stage == 1 and tap(later, game) is CardTap.START


@pytest.mark.parametrize("people", [(), (B,)], ids=["started again", "somebody picked"])
def test_a_stopped_card_goes_again_once_it_is_started_or_somebody_is_picked(people: tuple[PersonId, ...]) -> None:
    game = own()
    home = advance(sent(advance(start(game), game, HOUR).save, game), game, 2 * DAY).save
    again = sent(reloaded(home), game, *people)
    assert out(again) == (people or (A,)) and tap(again, game) is CardTap.STOP
    third = advance(again, game, 4 * DAY + HOUR).save
    assert out(third) == (people or (A,))


def test_a_stopped_card_is_started_again_while_its_last_trip_is_still_out() -> None:
    game = own()
    again = sent(sent(advance(start(game), game, HOUR).save, game), game)
    assert tap(again, game) is CardTap.STOP and out(advance(again, game, DAY + HOUR).save) == (A,)


def test_somebody_named_and_taken_off_leaves_the_card_stopped() -> None:
    game = own()
    off = sent(sent(advance(start(game), game, HOUR).save, game, B), game)
    assert out(advance(off, game, 3 * DAY).save) == ()


def test_a_card_that_waits_for_its_own_person_to_heal_can_be_stopped() -> None:
    game = own()
    home = advance(start(game), game, HOUR).save
    laid_up = advance(hurt(home, A, 2 * DAY + home.economy.time), game, DAY + 2 * HOUR).save
    assert out(laid_up) == () and tap(laid_up, game) is CardTap.STOP
    off = sent(laid_up, game)
    healed = advance(off, game, 4 * DAY).save
    assert out(healed) == () and tap(healed, game) is CardTap.START


def test_a_card_worked_at_a_share_is_left_alone_by_the_stop() -> None:
    game = own(at_share=True)
    save = advance(start(game), game, HOUR).save
    assert tap(save, game) is None and why(save, game).why is Why.GONE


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


def test_a_crews_card_with_outcomes_is_sent_by_its_tap() -> None:
    """Ruling 339."""
    won = Outcome(OutcomeId("won"), ALWAYS, (Case(ALWAYS, Fraction(1)),), {})
    game = made(walk(hours=None, doer=ByCrew(None), outcomes=(won,)))
    save = start(game)
    assert tap(save, game) is CardTap.START and state_of(save.economy, WALK).work is None
    assert why(save, game, A).why is Why.BAD_SHAPE
    going = sent(save, game)
    assert state_of(going.economy, WALK).work is not None and tap(going, game) is None


def test_a_card_that_is_there_to_be_read_asks_for_nobody() -> None:
    game = made(walk(stages=None, hours=None, work_hh=(), waits=NEVER, empty=(A,)))
    save = advance(start(game), game, DAY).save
    shown = next(c for c in view(save, game).cards if c.card == WALK)
    assert (save.economy.time, out(save), shown.one_tap, shown.most) == (DAY, (), None, 0)
    assert why(save, game, A).why is Why.GONE
