"""The words an amount is said with: the card's row in the opening is today's (SC23), and one of a thing is named in its singular."""
import tomllib
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.records import Screen
from ashfall_app.game.known import Seam
from ashfall_app.game.show.desk import Words
from ashfall_app.game.show.own import own_words
from ashfall_app.game.show.whole import shown
from tests.design.design_sheets import compiled
from tests.game.shown.test_view_small import OIL, WOOD, begun, book

MAINS = Path(__file__).parents[3] / "ashfall_app/rules/opening.toml"


def test_the_opening_says_a_need_in_mains_words_and_a_question_keeps_its_own() -> None:
    today = tomllib.loads(MAINS.read_text(encoding="utf-8"))["text"]
    said = own_words(compiled())
    assert said["wait/store"] == today["ui.card.needs"]
    assert said["wait/have"] == today["ui.card.have"]
    assert said["have"] == "You have {n}"


def test_a_price_has_the_singular_of_a_word_that_has_a_plural_and_none_for_the_rest() -> None:
    made = book()
    shed, *rest = made.cards.values()
    shed = replace(shed, inputs=(Case(ALWAYS, {WOOD: Fraction(5), OIL: Fraction(5)}),))
    wood = Screen("ui-words", "item:wood", ALWAYS, {"text": "plank", "plural": "planks"})
    made = replace(made, cards={c.id: c for c in (shed, *rest)}, screens=(*made.screens, wood))
    view = wire_view(shown(begun(made), made, Seam()))
    assert {p.store: (p.name, p.one) for c in view.cards for p in c.price} == {"wood": ("planks", "plank"), "oil": ("the oil", None)}


def test_one_meal_of_the_reserve_is_said_in_the_singular() -> None:
    """Ruling 537."""
    words = Words(compiled())
    assert words.one_of["reserve_meals"].startswith("meal in ")
    assert words.own["item:reserve_meals"] == words.one_of["reserve_meals"].replace("meal", "meals", 1)
