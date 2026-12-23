"""A party that goes by itself counts whoever it doesn't name (SC27, SC52, answers 552 and 556): everybody who really leaves, and by name those who go along."""
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.cards import ByParty, Member
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case, Condition
from ashfall_app.design.effects import CrewTarget, PersonTarget, Who
from ashfall_app.design.ids import PLAYER, CrewId, PersonId
from ashfall_app.design.records import Screen
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import view
from ashfall_app.game.screen import View
from tests.game.shown.leaks import leaks
from tests.game.shown.test_view_small import begun, book
from tests.story import small
from tests.story.conftest import made

WALK = CardId("walk")
BOB, CAT, DAN, EVE = (PersonId(p) for p in ("bob", "cat", "dan", "eve"))
YOU, CARTERS, SCRIBES = PersonTarget(PLAYER), CrewTarget(CrewId("carters")), CrewTarget(CrewId("scribes"))
CALLED = {"person:player": "You", "crew:carters": "The carters", "crew:scribes": "Kate's crew"}

__all__ = ["made"]


def going(people: tuple[PersonId, ...], along: tuple[Who, ...] = (), when: Condition = ALWAYS) -> Catalogue:
    """The walk goes by itself with `people`, and `along` go with them while `when` holds."""
    made = book()
    walk = made.cards[WALK]
    assert isinstance(walk.doer, ByParty)
    doer = replace(walk.doer, slots=(Case(ALWAYS, len(people)),), come=people, if_empty=people, waits=small.flag("met"),
                   along=tuple(Member(who, when) for who in along))
    named = (*people, *(who.person for who in along if isinstance(who, PersonTarget) and who.person != PLAYER))
    return replace(made, cards={**made.cards, WALK: replace(walk, doer=doer)},
                   people={**made.people, **{p: (Case(ALWAYS, True),) for p in named}},
                   screens=(*made.screens, *(Screen("ui-words", row, ALWAYS, {"text": text}) for row, text in CALLED.items())))


def shown(made: Catalogue, met: tuple[PersonId, ...]) -> View:
    save = begun(made)
    save = replace(save, page=replace(save.page, looked=replace(save.page.looked, people=frozenset(met))))
    got = view(save, made)
    assert leaks(got, save, made) == []
    return got


@pytest.mark.parametrize(("people", "along", "met", "unnamed"), [
    ((BOB, CAT, DAN), (), (BOB, CAT, DAN), 0),
    ((BOB, CAT, DAN, EVE), (), (BOB, CAT), 2),
    ((BOB, CAT, DAN), (), (BOB, CAT), 1),
    ((BOB, CAT, DAN), (), (), 3),
    ((BOB,), (), (), 1),
], ids=["all_named", "two_more", "one_more", "none_named", "none_named_one"])
def test_everybody_who_leaves_is_named_or_counted(people: tuple[PersonId, ...], along: tuple[Who, ...], met: tuple[PersonId, ...], unnamed: int):
    [card] = [c for c in shown(going(people, along), met).cards if c.card == WALK]
    assert card.if_empty is not None and card.if_empty.people == tuple(p for p in people if p in met)
    assert card.if_empty.unnamed == unnamed


@pytest.mark.parametrize(("people", "along", "met", "named", "unnamed"), [
    ((BOB,), (PersonTarget(DAN),), (BOB, DAN), ("Dan",), 0),
    ((BOB, CAT), (PersonTarget(DAN),), (BOB,), (), 2),
    ((BOB, CAT), (YOU,), (BOB, CAT), ("you",), 0),
    ((BOB, CAT), (YOU,), (BOB,), ("you",), 1),
    ((BOB,), (YOU, PersonTarget(DAN)), (BOB, DAN), ("Dan", "you"), 0),
    ((BOB,), (CARTERS,), (BOB,), ("the carters",), 0),
    ((BOB, CAT), (CARTERS,), (BOB,), ("the carters",), 1),
    ((BOB,), (SCRIBES,), (BOB,), ("Kate's crew",), 0),
    ((BOB,), (YOU, CARTERS), (BOB,), ("the carters", "you"), 0),
], ids=["a_met_one", "an_unmet_one", "the_player", "the_player_and_a_count", "the_player_last", "a_crew", "a_crew_and_a_count",
        "a_crew_with_no_article", "a_crew_and_the_player"])
def test_those_who_go_along_are_named(people: tuple[PersonId, ...], along: tuple[Who, ...], met: tuple[PersonId, ...], named: tuple[str, ...],
                                      unnamed: int):
    got = shown(going(people, along), met)
    [card] = [c for c in got.cards if c.card == WALK]
    assert card.if_empty is not None and (card.if_empty.along, card.if_empty.unnamed) == (named, unnamed)
    [wire] = [c.if_empty for c in wire_view(got).cards if c.card == WALK]
    assert wire is not None and (wire.along, wire.unnamed) == (list(named), unnamed)


@pytest.mark.parametrize("along", [YOU, CARTERS], ids=["the_player", "a_crew"])
def test_nobody_is_named_as_going_along_while_the_card_does_not_say_so(along: Who):
    [card] = [c for c in shown(going((BOB,), (along,), small.flag("met")), (BOB,)).cards if c.card == WALK]
    assert card.if_empty is None or card.if_empty.along == ()


def test_the_sheets_name_every_crew_that_goes_along(made: Catalogue):
    who = [m.who for c in made.cards.values() if isinstance(c.doer, ByParty) for m in c.doer.along]
    crews = {w.crew for w in who if isinstance(w, CrewTarget)}
    assert crews and PersonTarget(PLAYER) in who
    rows = {s.id for s in made.screens if s.kind == "ui-words"}
    assert {"person:player", *(f"crew:{c}" for c in crews)} <= rows
