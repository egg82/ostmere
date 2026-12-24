"""Every card that takes something from the stores and is started from its tile says what it is good for (SC23), in a field of its
own that is null on any other."""
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.cards import ByParty, Card
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import new_save
from ashfall_app.game.known import Seam
from ashfall_app.game.show.cards import cards
from ashfall_app.game.show.desk import desk
from ashfall_app.game.views.choices import CardView
from tests.api.reset.view_made import made_view
from tests.story.conftest import made

__all__ = ["made"]

OPENING = "i-0"
TILE = 40


def rows(made: Catalogue) -> dict[str, str]:
    return {s.id.removeprefix("upside:"): str(s.fields["text"]) for s in made.screens if s.id.startswith("upside:")}


def takes_and_is_tapped(card: Card) -> bool:
    return any(case.value for case in card.inputs) and not (card.standing or card.settings or card.passes or card.at_dawn or card.at_once
                                      or isinstance(card.doer, ByParty))


@pytest.fixture(scope="module")
def every(made: Catalogue) -> dict[str, CardView]:
    """Each card of the catalogue as it is sent, on screen or not."""
    d = desk(new_save(made, 11, 0), made, Seam())
    d.__dict__["cards"] = tuple(made.cards.values())
    return {str(c.card): c for c in cards(d)}


def test_the_cards_with_a_line_are_those_that_take_something_and_are_tapped(made: Catalogue, every: dict[str, CardView]) -> None:
    later = {str(c.id) for c in made.cards.values() if c.stretch != OPENING}
    want = {str(c.id) for c in made.cards.values() if str(c.id) in later and takes_and_is_tapped(c)}
    has = {i for i, card in every.items() if card.upside is not None}
    assert want and want - has == set(), "a card that should say it and doesn't"
    assert has & later - want == set(), "a card that says it and shouldn't"
    assert has - set(rows(made)) == set() and set(rows(made)) - set(made.cards) == set()
    assert has - later, "the opening's are there too"


def test_a_later_cards_line_is_its_row(made: Catalogue, every: dict[str, CardView]) -> None:
    shared = {i: text for i, text in rows(made).items() if made.cards[CardId(i)].stretch != OPENING}
    assert {i: every[i].upside for i in shared} == shared


def test_no_line_is_too_long_has_a_hole_or_is_said_twice(made: Catalogue, every: dict[str, CardView]) -> None:
    """The length is SC23's for the sheets' own rows. The opening's are main's words with figures filled in."""
    said = {i: (c.upside, c.lines) for i, c in every.items() if c.upside is not None}
    assert said
    assert [i for i, (up, _) in said.items() if not up or "{" in up] == []
    assert [i for i, (up, _) in said.items() if made.cards[CardId(i)].stretch != OPENING and len(up) > TILE] == []
    assert [i for i, (up, lines) in said.items() if up in lines] == []


@pytest.mark.parametrize("upside", ["It stays dry.", None])
def test_the_wire_sends_it_or_null(upside: str | None) -> None:
    got = made_view()
    [card] = got.cards
    [sent] = wire_view(replace(got, cards=(replace(card, upside=upside),))).cards
    assert sent.model_dump()["upside"] == upside and "upside" in sent.model_dump()
