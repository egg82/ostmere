"""Each skill's row on the town's page (SC3): its level, the bar to the next, what that brings and the cards on screen that raise it."""

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.cards import Card
from ashfall_app.game.api import view
from tests.game.shown.random_saves import random_save
from tests.story.conftest import made

__all__ = ["made"]

@pytest.mark.parametrize("first", range(0, 12, 2))
def test_a_row_names_only_cards_on_screen_that_raise_it(made: Catalogue, first: int) -> None:
    raised = 0
    for seed in range(first, first + 2):
        got = view(random_save(made, seed, False), made)
        for row in got.skills:
            cards: list[Card] = [made.cards[c] for c in row.raised_by]
            assert {c.id for c in cards} <= {c.card for c in got.cards} and not any(c.lesson for c in cards)
            assert all(any(case.value == row.skill for case in c.skill) for c in cards)
            raised += len(cards)
    assert raised > 0
