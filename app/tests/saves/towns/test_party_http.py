"""The party board over real HTTP (SC27, SC29)."""
from dataclasses import replace
from fractions import Fraction
from typing import Any

from ashfall_app.design.cards import Outcome
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.ids import PLAYER, OutcomeId
from ashfall_app.design.records import Screen
from ashfall_app.engine.core.ids import CardId
from tests.economy.cardlife.test_parties import A, B, C, walk
from tests.saves.towns.conftest import GAME, SHOWN, Town
from tests.story.small import flag, line

WALK = CardId("walk")


def served(town: Town, **more: Any) -> Any:
    """The made-up game with one job for a party, begun and its scene read, which all three are in. The view."""
    card = walk(odds_known=ALWAYS, outcomes=(Outcome(OutcomeId("won"), ALWAYS, (Case(ALWAYS, Fraction(1)),), {}),), **more)
    names = (*(Screen("people", p, ALWAYS, {"name": f"the {p}"}) for p in (A, B, C)),
             Screen("ui-words", "outcome:won", ALWAYS, {"kind": "outcome", "text": "it is won"}))
    beats = {name: replace(beat, who=(*beat.who, A, B, C)) for name, beat in GAME.beats.items()}
    game = replace(GAME, beats=beats, cards={**GAME.cards, WALK: card}, screens=(*GAME.screens, *names),
                   people={**GAME.people, **{p: (Case[bool](ALWAYS, True),) for p in (A, B, C)}},
                   lines={**GAME.lines, "card:walk": (line("name_walk", "card:walk"),)})
    town.serve(catalogue=game)
    town.begin()
    return town.act(SHOWN, town.open()["view"]["actions"])["view"]


def test_the_board_of_a_card_whose_odds_are_known_names_what_can_come_of_it(town: Town) -> None:
    view = served(town)
    got: Any = town.post("/party", {"after": view["actions"], "card": WALK, "person_ids": [PLAYER]})
    assert got.status_code == 200 and got.json()["kind"] == "party", got.text
    assert got.json()["party"]["odds"] == {"known": True, "chances": [{"outcome": "won", "name": "it is won", "percent": 100}]}


def walk_of(view: Any) -> Any:
    return next(c for c in view["cards"] if c["card"] == WALK)


def test_a_card_says_who_goes_if_nobody_is_sent_as_the_board_would_have_them_picked(town: Town) -> None:
    view = served(town, empty=(A,), waits=flag("never"), inputs={"ore": 99})
    said = walk_of(view)["if_empty"]
    asked = town.post("/party", {"after": view["actions"], "card": WALK, "person_ids": [A]}).json()["party"]
    assert [t["id"] for t in said["going"]] == [A] and said == asked


def test_a_card_that_waits_to_be_sent_says_that_nobody_goes(town: Town) -> None:
    assert walk_of(served(town, empty=(A,), waits=ALWAYS, inputs={"ore": 99}))["if_empty"] is None
