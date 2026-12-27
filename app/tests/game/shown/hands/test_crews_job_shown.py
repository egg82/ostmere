"""While a crew's job has a person, the view's `job` on their day names it, as the player's own day names a tapped one (781)."""
from dataclasses import replace
from fractions import Fraction


from ashfall_app.design.cards import ByCrew, Crew, Member
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import CrewTarget, PersonTarget
from ashfall_app.design.ids import StretchId
from ashfall_app.design.records import Screen
from ashfall_app.engine.core.ids import CardId
from tests.economy.small import card, line
from tests.game.shown.test_people_listed import ANN, BOB, HEARTH, game

CARVE = CardId("carve")
WALLS = replace(card("walls"), doer=ByCrew(CrewTarget(HEARTH)), work_hh=(Case(ALWAYS, Fraction(80)),))
QUARRY = replace(line("ore", {"wood": 1}), doer=ByCrew(CrewTarget(HEARTH)))


def crewed(size: int | None, beside: bool = False) -> Catalogue:
    made = game(CARVE)
    members = (ANN,) if size == 1 else (ANN, BOB)
    crew = Crew(HEARTH, ALWAYS, None, tuple(Member(PersonTarget(who), ALWAYS) for who in members), size, (), StretchId("i-0"))
    word = Screen("ui-words", "crew:hearth", ALWAYS, {"kind": "crew", "text": "The hearth crew"})
    lines = {**made.lines, "card:walls": (replace(made.lines["card:carve"][0], id="name_walls", text="name_walls"),)}
    return replace(made, cards={**made.cards, WALLS.id: WALLS, **({QUARRY.id: QUARRY} if beside else {})}, lines={**lines, "card:ore": (replace(made.lines["card:carve"][0], id="name_ore", text="name_ore"),)}, crews=(crew,), screens=(*made.screens, word))
