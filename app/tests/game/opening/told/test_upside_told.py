"""A card of the opening says what it is worth, in main's words with main's figures."""
from dataclasses import replace
from functools import cache

import pytest

from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.records import Screen
from ashfall_app.game.api import view
from tests.design.opening.opening_sheets import rows
from tests.design.opening.test_opening_is_mains import main, old, words
from tests.game.opening.player import begun, catalogue

FIGURES = {"make_stool": ["+50%"], "build_fireback": ["-33.33%"], "build_larder": ["+100%", "+200%"], "screen_fire": ["-25%"],
           "build_woodstack": ["+100%"], "build_shelter": ["+20%"], "raised_bed": ["+30%"]}
WAITS = {"build_lean_to"}
"""Its effect isn't in the sheets yet: owed.jsonl has it."""


@cache
def told() -> dict[str, tuple[str, ...]]:
    made = catalogue()[0]
    opened = replace(made, cards={i: replace(c, when=ALWAYS) if i in {*FIGURES, *WAITS, "weave_wattle", "n1_weave_wattle"} else c
                                  for i, c in made.cards.items()},
                     screens=(*made.screens, *(Screen("ui-words", f"upside:{i}", ALWAYS, {"text": "{pct} more"}) for i in sorted(WAITS))))
    return {str(c.card): c.lines for c in view(begun(opened).save, opened).cards}


@pytest.mark.parametrize("card", FIGURES)
def test_an_upside_has_mains_words_and_figures(card: str) -> None:
    (row,) = [c for c in old("cards") if c["id"] == card]
    asked = [m["amount_bp"] - 10000 for part in ("outcome", "finished") for m in row.get(part, {}).get("modifiers", ())]
    assert [f"{bp / 100:+.2f}".rstrip("0").rstrip(".") + "%" for bp in asked] == FIGURES[card]
    said = words()[row["upside_key"]]
    for mark, by in zip(("{pct}", "{pct_b}"), FIGURES[card], strict=False):
        said = said.replace(mark, by)
    assert "{" not in said and told()[card][-1] == said


@pytest.mark.parametrize("card", ["weave_wattle", "n1_weave_wattle"])
def test_one_that_names_what_a_store_holds_has_its_cap(card: str) -> None:
    (store,) = [s for s in old("stores") if s["id"] == "wattle"]
    assert told()[card][-1] == words()[main()[2]["town_cards"][0]["upside_key"]].replace("{cap}", str(store["cap_items"]))


def test_one_whose_effect_is_not_built_says_nothing() -> None:
    left = {r["id"] for r in rows("owed") if r["field"] == "upside_key"}
    assert left == WAITS
    assert all(told()[card] == () for card in WAITS)
