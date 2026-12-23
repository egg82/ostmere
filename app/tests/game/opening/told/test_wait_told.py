"""A card of the opening that can't start says what it waits for, in main's words for that kind of need."""
from dataclasses import replace
from functools import cache

import pytest

from ashfall_app.api.game.convert_work import block
from ashfall_app.api.game.names import Names
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.actions import Refusal, Why
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from ashfall_app.game.work import Named
from tests.design.opening.test_opening_is_mains import old, words
from tests.game.opening.player import begun, catalogue


@cache
def real() -> tuple[Catalogue, Save]:
    made = catalogue()[0]
    return made, begun(made).save


def told(card: str, *done: str) -> str | None:
    made, save = real()
    finished = {CardId(c): CardState(stage=made.cards[CardId(c)].stages or 1) for c in done}
    save = replace(save, economy=replace(save.economy, cards={**save.economy.cards, **finished}))
    return view(save, made, Refusal(Why.GREYED, card=CardId(card))).names.get((Named.NEED, card))


@pytest.mark.parametrize(("card", "key", "fill"), [
    ("ring_it", "ui.card.needs_step", {"{card}": "clear_spot", "{n}": 2}),
    ("take_stock", "ui.card.needs_step", {"{card}": "build_larder", "{n}": 1}),
    ("make_stool", "ui.card.needs_skill", {"{skill}": "skill_woodcutting", "{n}": 2}),
    ("look_out", "ui.card.opens", {"{when}": "ui.when.night_end"}),
    ("make_room", "ui.card.opens", {"{when}": "ui.when.night_end"}),
])
def test_each_kind_of_need_has_mains_words(card: str, key: str, fill: dict[str, str | int]) -> None:
    said, labels = words()[key], {c["id"]: c["label_key"] for c in old("cards")}
    for mark, by in fill.items():
        assert mark in said
        said = said.replace(mark, words()[labels.get(by, by)] if isinstance(by, str) else str(by))
    assert told(card) == said


def test_a_store_that_has_not_opened_is_never_named() -> None:
    assert told("strike_fire") is not None
    assert told("strike_fire", "ring_it") is None, "it waits for two stores that the player hasn't been shown"


def test_a_store_that_has_opened_is_named_with_what_it_takes() -> None:
    want = words()["ui.card.needs"].replace("{store}", words()["store_smoked"]).replace("{n}", "6")
    assert told("take_stock", "build_smoke_rack") == want


def test_the_wire_says_it_as_the_reason() -> None:
    made, save = real()
    seen = view(save, made, Refusal(Why.GREYED, card=CardId("make_stool")))
    sent = block(Names(seen), Refusal(Why.GREYED, card=CardId("make_stool")))
    assert sent and sent.reason == told("make_stool")
