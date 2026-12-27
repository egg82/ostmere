"""The view of the real catalogue: nothing in it that the save may not show, and quick enough late in the game."""
from collections import Counter
from time import thread_time

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from ashfall_app.game.screen import View
from tests.game.late_save import Ids, late_save
from tests.game.shown.leaks import leaks
from tests.game.shown.random_saves import random_save
from tests.story.conftest import made

__all__ = ["made"]


def off(got: View) -> list[tuple[str, int, int]]:
    """The counted stores whose rows don't add up to the rate, the carts' share with it (SC46, 667), each with both."""
    return [(s.store, sum(by for _, by in s.sources), s.now.rate + s.carted) for s in got.stores
            if s.now is not None and sum(by for _, by in s.sources) != s.now.rate + s.carted]


@pytest.fixture(scope="module", params=range(60))
def seen(made: Catalogue, request: pytest.FixtureRequest) -> tuple[Save, View]:
    """A save by chance and what the page gets of it; every other one has a scene that is unread."""
    save = random_save(made, request.param, unread=request.param % 2 == 1)
    got = view(save, made)
    assert len(got.cards) + len(got.questions) > 0 and got.ended and bool(got.scene) == (request.param % 2 == 1)
    return save, got


def test_a_view_holds_only_what_its_save_may_show(made: Catalogue, seen: tuple[Save, View]) -> None:
    save, got = seen
    assert Counter(leaks(got, save, made)) == {}


def test_a_views_rows_add_up_and_it_goes_on_the_wire(seen: tuple[Save, View]) -> None:
    save, got = seen
    assert off(got) == []
    assert wire_view(got).at == save.economy.time


def test_every_answers_button_and_text_has_a_line_whatever_holds(made: Catalogue) -> None:
    seats = {line.id: (where, line.seq) for where, lines in made.lines.items() for line in lines}
    always = {(where, line.seq) for where, lines in made.lines.items() for line in lines
              if line.when == ALWAYS and line.hush == ALWAYS and line.text}
    answers = [a for q in made.questions.values() for a in (*q.answers, *q.changes)]
    assert len(answers) > 1_000
    assert [(a.id, key) for a in answers for key in a.card if seats[key] not in always] == []
    assert min(len(a.card) for a in answers) == 2


def test_the_late_save_is_shown(made: Catalogue) -> None:
    save = late_save(Ids.of(made))
    began = thread_time()
    got = view(save, made)
    took = thread_time() - began
    print(f"late view {took:.3f} s")
    assert got.cards and wire_view(got).cards and off(got) == []
