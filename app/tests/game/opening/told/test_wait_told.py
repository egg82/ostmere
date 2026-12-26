"""A card of the opening that can't start says every need it still waits for, in main's words and order, one line each."""
from dataclasses import replace
from functools import cache

import pytest

from ashfall_app.api.game.convert_work import block
from ashfall_app.api.game.names import Names
from ashfall_app.api.game.work import Block
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.ids import StretchId
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId, StoreId
from ashfall_app.engine.core.segments import Segment
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.actions import Refusal, Why
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from ashfall_app.game.views.choices import CardView
from ashfall_app.game.work import Matters, Named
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


def test_a_store_that_no_work_makes_is_told_as_the_level_it_is_found_at() -> None:
    assert told("strike_fire", "ring_it") == [
        mains("ui.card.needs_skill", 1, skill="skill_scavenging", n=2), mains("ui.card.needs", 0, store="store_nails", n=1)]


def test_every_unmet_need_is_told_and_a_short_one_says_what_there_is() -> None:
    assert told("take_stock", "build_smoke_rack", held={"smoked": 2, "roots": 5}, opened=("roots",)) == [
        mains("ui.card.needs", 2, store="store_smoked", n=6),
        mains("ui.card.needs", 5, store="store_roots", n=12),
        mains("ui.card.needs_step", 0, card="build_larder", n=1)]


def parts(card: str, *done: str, held: dict[str, int] | None = None, opened: tuple[str, ...] = ()) -> list[tuple[str, int | None]]:
    """What the wire sends of each need apart, each held against the line that says both."""
    got = wired(card, *done, held=held, opened=opened)
    have = words()["ui.card.have"]
    assert got.unmet == [p.asked + ("" if p.have is None else have.replace("{have}", str(p.have))) for p in got.halves]
    return [(p.asked, p.have) for p in got.halves]


@pytest.mark.parametrize(("card", "done", "want"), [
    ("ring_it", (), [("ui.card.needs_step", 0, {"card": "clear_spot", "n": 2})]),
    ("make_stool", (), [("ui.card.needs_skill", 1, {"skill": "skill_woodcutting", "n": 2})]),
    ("strike_fire", ("ring_it",), [("ui.card.needs_skill", 1, {"skill": "skill_scavenging", "n": 2}),
                                  ("ui.card.needs", 0, {"store": "store_nails", "n": 1})]),
    ("look_out", (), [("ui.card.opens", None, {"when": "ui.when.night_end"})]),
])
def test_what_a_need_asks_and_what_there_is_are_sent_apart(card: str, done: tuple[str, ...],
                                                           want: list[tuple[str, int | None, dict[str, str | int]]]) -> None:
    assert parts(card, *done) == [(mains(key, None, **fill), have) for key, have, fill in want]


def test_a_short_stores_need_is_sent_apart_too() -> None:
    assert parts("take_stock", "build_smoke_rack", "build_larder", held={"smoked": 6, "roots": 11}, opened=("roots",)) == [
        (mains("ui.card.needs", store="store_roots", n=12), 11)]


@pytest.mark.parametrize(("card", "have"), [("make_stool", 1), ("look_out", None)])
def test_a_closed_cards_need_is_sent_apart(card: str, have: int | None) -> None:
    got = closed(card)
    assert got.unmet_need is not None and got.unmet_halves is not None
    assert got.unmet_halves.have == have
    said = "" if have is None else words()["ui.card.have"].replace("{have}", str(have))
    assert got.unmet_need == got.unmet_halves.asked + said


def test_a_need_that_is_met_has_no_line() -> None:
    assert told("take_stock", "build_smoke_rack", "build_larder", held={"smoked": 6, "roots": 11}, opened=("roots",)) == [
        mains("ui.card.needs", 11, store="store_roots", n=12)]


def test_stores_come_before_steps_as_main_draws_them() -> None:
    assert told("strike_fire", opened=("flint", "nails")) == [
        mains("ui.card.needs_skill", 1, skill="skill_scavenging", n=2),
        mains("ui.card.needs", 0, store="store_nails", n=1),
        mains("ui.card.needs_step", 0, card="ring_it", n=1)]


def test_a_store_is_named_whether_it_has_opened_or_not() -> None:
    assert told("strike_fire") == told("strike_fire", opened=("flint", "nails"))
    assert told("strike_fire", "ring_it", held={"flint": 1}) == [mains("ui.card.needs", 0, store="store_nails", n=1)]


def wired(card: str, *done: str, held: dict[str, int] | None = None, opened: tuple[str, ...] = (),
          wordless: str = "") -> Block:
    made, save = real()
    made = replace(made, screens=tuple(s for s in made.screens if s.id != f"item:{wordless}"))
    shown = {**made.opens.stores, **{StoreId(s): ALWAYS for s in opened}}
    made = replace(made, opens=replace(made.opens, stores=shown))
    finished = {CardId(c): CardState(stage=made.cards[CardId(c)].stages or 1) for c in done}
    stocked = {StoreId(s): Segment(0, n * QUANTITY_SCALE, 0) for s, n in (held or {}).items()}
    save = replace(save, economy=replace(save.economy, cards={**save.economy.cards, **finished}, stores={**save.economy.stores, **stocked}))
    why = Refusal(Why.GREYED, card=CardId(card))
    got = block(Names(view(save, made, why)), why)
    assert got
    return got


def sent(card: str, *done: str, wordless: str = "", **held: int) -> tuple[str | None, list[str]]:
    got = wired(card, *done, held=held, wordless=wordless)
    return got.reason, got.unmet


def test_the_wire_sends_the_lines_and_no_general_one_beside_them() -> None:
    assert sent("make_stool") == (None, told("make_stool"))


def test_the_wire_sends_the_general_line_where_there_is_none() -> None:
    reason, unmet = sent("strike_fire", "ring_it", wordless="nails", flint=1)
    assert unmet == [] and reason


def closed(card: str, *done: str, later: bool = False, wordless: str = "", **held: int) -> CardView:
    """The card's face. `later`: as a card of a stretch after the opening."""
    made, save = real()
    made = replace(made, screens=tuple(s for s in made.screens if s.id != f"item:{wordless}"))
    shown = replace(made.cards[CardId(card)], when=ALWAYS)
    made = replace(made, cards={**made.cards, CardId(card): replace(shown, stretch=StretchId("later")) if later else shown})
    finished = {CardId(c): CardState(stage=made.cards[CardId(c)].stages or 1) for c in done}
    stocked = {StoreId(s): Segment(0, n * QUANTITY_SCALE, 0) for s, n in held.items()}
    economy = replace(save.economy, cards={**save.economy.cards, **finished}, stores={**save.economy.stores, **stocked})
    [got] = [c for c in view(replace(save, economy=economy), made).cards if c.card == card]
    return got


@pytest.mark.parametrize("later", [False, True])
def test_a_closed_card_with_an_unmet_need_shows_it_and_not_its_price(later: bool) -> None:
    got = closed("make_stool", later=later, dry_wood=12)
    assert (got.matters, got.unmet_need) == (Matters.NEED, told("make_stool")[0])


def test_a_need_goes_before_a_short_pile() -> None:
    got = closed("make_stool", dry_wood=1)
    assert any(have is not None and have < need for _, have, need in got.inputs), "the case is of a card short as well"
    assert (got.matters, got.unmet_need) == (Matters.NEED, told("make_stool")[0])


def test_a_need_with_no_words_leaves_the_price() -> None:
    got = closed("strike_fire", "ring_it", wordless="nails", dry_wood=12, flint=1)
    assert (got.matters, got.unmet_need) == (Matters.PRICE, None)
