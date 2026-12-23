"""A card of the opening that can't start says every need it still waits for, in main's words and order, one line each."""
from dataclasses import replace
from functools import cache

import pytest

from ashfall_app.api.game.convert_work import block
from ashfall_app.api.game.names import Names
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import QUANTITY_SCALE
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


def told(card: str, *done: str, held: dict[str, int] | None = None, opened: tuple[str, ...] = ()) -> list[str]:
    """`held` is items in a store; `opened` is stores shown from the start."""
    made, save = real()
    shown = {**made.opens.stores, **{StoreId(s): ALWAYS for s in opened}}
    made = replace(made, opens=replace(made.opens, stores=shown))
    finished = {CardId(c): CardState(stage=made.cards[CardId(c)].stages or 1) for c in done}
    stocked = {StoreId(s): Segment(0, n * QUANTITY_SCALE, 0) for s, n in (held or {}).items()}
    economy = replace(save.economy, cards={**save.economy.cards, **finished}, stores={**save.economy.stores, **stocked})
    seen = view(replace(save, economy=economy), made, Refusal(Why.GREYED, card=CardId(card)))
    return Names(seen).listed(Named.NEED, card)


def mains(key: str, have: int | None = None, **fill: str | int) -> str:
    """`card` is main's id of a card; `skill` and `store` are main's keys for a name."""
    said, labels = words()[key], {c["id"]: c["label_key"] for c in old("cards")}
    for mark, by in fill.items():
        assert f"{{{mark}}}" in said
        said = said.replace(f"{{{mark}}}", words()[labels.get(by, by)] if isinstance(by, str) else str(by))
    return said if have is None else said + words()["ui.card.have"].replace("{have}", str(have))


@pytest.mark.parametrize(("card", "want"), [
    ("ring_it", [("ui.card.needs_step", 0, {"card": "clear_spot", "n": 2})]),
    ("make_stool", [("ui.card.needs_skill", 1, {"skill": "skill_woodcutting", "n": 2})]),
    ("look_out", [("ui.card.opens", None, {"when": "ui.when.night_end"})]),
    ("make_room", [("ui.card.opens", None, {"when": "ui.when.night_end"})]),
])
def test_each_kind_of_need_has_mains_words(card: str, want: list[tuple[str, int | None, dict[str, str | int]]]) -> None:
    assert told(card) == [mains(key, have, **fill) for key, have, fill in want]


def test_every_unmet_need_is_told_and_a_short_one_says_what_there_is() -> None:
    assert told("take_stock", "build_smoke_rack", held={"smoked": 2, "roots": 5}, opened=("roots",)) == [
        mains("ui.card.needs", 2, store="store_smoked", n=6),
        mains("ui.card.needs", 5, store="store_roots", n=12),
        mains("ui.card.needs_step", 0, card="build_larder", n=1)]


def test_a_need_that_is_met_has_no_line() -> None:
    assert told("take_stock", "build_smoke_rack", "build_larder", held={"smoked": 6, "roots": 11}, opened=("roots",)) == [
        mains("ui.card.needs", 11, store="store_roots", n=12)]


def test_stores_come_before_steps_as_main_draws_them() -> None:
    assert told("strike_fire", opened=("flint", "nails")) == [
        mains("ui.card.needs", 0, store="store_flint", n=1),
        mains("ui.card.needs", 0, store="store_nails", n=1),
        mains("ui.card.needs_step", 0, card="ring_it", n=1)]


def test_a_store_that_has_not_opened_is_never_named() -> None:
    assert told("strike_fire") == [mains("ui.card.needs_step", 0, card="ring_it", n=1)]
    assert told("strike_fire", "ring_it") == [], "it waits for two stores that the player hasn't been shown"


def sent(card: str, *done: str) -> tuple[str | None, list[str]]:
    made, save = real()
    finished = {CardId(c): CardState(stage=made.cards[CardId(c)].stages or 1) for c in done}
    save = replace(save, economy=replace(save.economy, cards={**save.economy.cards, **finished}))
    why = Refusal(Why.GREYED, card=CardId(card))
    got = block(Names(view(save, made, why)), why)
    assert got
    return got.reason, got.unmet


def test_the_wire_sends_the_lines_and_no_general_one_beside_them() -> None:
    assert sent("make_stool") == (None, told("make_stool"))


def test_the_wire_sends_the_general_line_where_there_is_none() -> None:
    reason, unmet = sent("strike_fire", "ring_it")
    assert unmet == [] and reason
