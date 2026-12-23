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
    """The made-up game with one job for a party, begun and its scene read. The view."""
    card = walk(odds_known=ALWAYS, outcomes=(Outcome(OutcomeId("won"), ALWAYS, (Case(ALWAYS, Fraction(1)),), {}),), **more)
    names = (*(Screen("people", p, ALWAYS, {"name": f"the {p}"}) for p in (A, B, C)),
             Screen("ui-words", "outcome:won", ALWAYS, {"kind": "outcome", "text": "it is won"}))
    game = replace(GAME, cards={**GAME.cards, WALK: card}, screens=(*GAME.screens, *names),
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
