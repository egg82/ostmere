"""What today's picture of the opening shows beside what is built, and when the town's picture has it."""
from dataclasses import replace

import pytest

from ashfall_app.economy.skills.tops import HOUR
from ashfall_app.economy.state import CardState, Learned
from ashfall_app.economy.stores import put
from ashfall_app.engine.core.ids import CardId, SkillId, StoreId
from ashfall_app.engine.core.units import QUANTITY_SCALE
from ashfall_app.game.api import new_save
from ashfall_app.game.drawn import Layer, Light
from ashfall_app.game.joint import facts_of, settled
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.town import picture
from ashfall_app.design.ids import PlaceId
from tests.design.design_sheets import compiled
from tests.game.opening.drawn.test_still_drawn import put_so
from tests.game.opening.test_handover import FIRST, before, made, over


@pytest.fixture(scope="module", autouse=True)
def sheets() -> None:
    """Timed apart from the checks: the first to ask compiles them."""
    compiled()
    made()


def holding(save: Save, **stores: int) -> Save:
    """The save with this much in these stores, and what follows from it settled."""
    had = {StoreId(s): put(n * QUANTITY_SCALE, save.economy.time) for s, n in stores.items()}
    return settled(replace(save, economy=replace(save.economy, stores={**save.economy.stores, **had})), compiled(), Seam())


def states_of(save: Save) -> dict[str, str | None]:
    """Each piece of the town's picture, and the state it is in."""
    got = picture(compiled(), facts_of(save, compiled(), Seam()), PlaceId("town"), Light.DAY)
    assert got is not None
    return {p.piece: p.state for p in got.pieces}


HEAPS = {"stones": ("opened_stones", {1: "one", 3: "two", 6: "third"}),
         "damp_wood": ("opened_damp", {1: "one", 4: "two", 8: "three"}),
         "dry_wood": ("opened_dry", {1: "one", 4: "two"})}
"""By store: its heap, and the least held at which each size is shown. The stones' last is drawn by itself, over the two."""


@pytest.mark.parametrize("store", HEAPS)
def test_a_heap_is_as_large_as_what_is_held(store: str) -> None:
    piece, sizes = HEAPS[store]
    start = new_save(compiled(), 1, FIRST)
    assert piece not in states_of(start)
    levels = sorted({n for size in sizes for n in (size, size - 1) if n})
    expected = [sizes[max(size for size in sizes if size <= n)] for n in levels]
    assert [states_of(holding(start, **{store: n}))[piece] for n in levels] == expected
    full = holding(start, **{store: max(sizes)})
    assert states_of(holding(full, **{store: 1}))[piece] == sizes[1]
    assert piece not in states_of(holding(full, **{store: 0}))


@pytest.mark.parametrize("store", HEAPS)
def test_a_heap_ends_with_the_opening(store: str) -> None:
    piece, sizes = HEAPS[store]
    was = holding(before("base"), **{store: max(sizes)})
    assert piece in states_of(was)
    assert piece not in states_of(over(was))


def at_card(save: Save, card: str, stage: int, working: bool = False) -> Save:
    """The save with this card so often done, and at work or not."""
    state = CardState(stage=stage, ends=save.economy.time + 1 if working else None)
    return settled(replace(save, economy=replace(save.economy, cards={**save.economy.cards, CardId(card): state})), compiled(), Seam())


def test_the_drying_rail_is_there_from_the_first_drying_and_holds_wood_while_it_runs() -> None:
    start = new_save(compiled(), 1, FIRST)
    saves = (start, at_card(start, "lay_to_dry", 0, working=True), at_card(start, "lay_to_dry", 1), at_card(start, "lay_to_dry", 1, working=True))
    assert [states_of(save).get("opened_drying") for save in saves] == [None, "drying", "bare", "drying"]


def test_the_birch_lies_felled_once_wood_has_been_cut() -> None:
    start = new_save(compiled(), 1, FIRST)
    skills = {**start.economy.skills, SkillId("woodcutting"): Learned(put(HOUR, start.economy.time))}
    cut = settled(replace(start, economy=replace(start.economy, skills=skills)), compiled(), Seam())
    assert [states_of(save).get("opened_birch") for save in (start, cut)] == [None, "felled"]


def test_there_is_a_snare_for_each_that_has_been_set() -> None:
    start = new_save(compiled(), 1, FIRST)
    assert [states_of(at_card(start, "set_snare", n)).get("opened_snares") for n in range(4)] == [None, "one", "two", "three"]


@pytest.mark.parametrize("card", ["smoke_catch", "smoke_roots"])
def test_strips_hang_on_the_rack_while_it_smokes(card: str) -> None:
    start = new_save(compiled(), 1, FIRST)
    saves = (start, at_card(start, card, 0, working=True), at_card(start, card, 1))
    assert [states_of(save).get("opened_strips") for save in saves] == [None, "hung", None]


def test_the_strips_end_with_the_opening_as_their_cards_do() -> None:
    was = at_card(before("base"), "smoke_catch", 0, working=True)
    assert "opened_strips" in states_of(was)
    assert "opened_strips" not in states_of(over(was))


def test_the_prints_lie_in_the_ash_from_when_they_are_seen_to_the_openings_end() -> None:
    start = new_save(compiled(), 1, FIRST)
    was = put_so(before("base"), "t_prints")
    saves = (start, put_so(start, "t_prints"), was, over(was))
    assert [states_of(save).get("opened_prints") for save in saves] == [None, "line", "line", None]
    got = picture(compiled(), facts_of(was, compiled(), Seam()), PlaceId("town"), Light.DAY)
    assert got is not None
    assert [p.layer for p in got.pieces if p.piece == "opened_prints"] == [Layer.GROUND]


def drawn_with(stones: int) -> list[str]:
    """The town's list is in the order it is drawn in."""
    was = put_so(holding(before("base"), stones=stones), "t_stack")
    was = at_card(at_card(was, "build_smoke_rack", 1), "smoke_catch", 0, working=True)
    got = picture(compiled(), facts_of(was, compiled(), Seam()), PlaceId("town"), Light.DAY)
    assert got is not None
    return [p.piece for p in got.pieces]


def test_the_strips_are_drawn_over_their_rack() -> None:
    drawn = drawn_with(6)
    assert drawn.index("opened_rack") < drawn.index("opened_strips")


@pytest.mark.parametrize(("stones", "heap"), [(1, ["under"]), (3, ["under"]), (6, ["under", "over"])])
def test_the_birch_lies_over_the_stones_until_the_heaps_last_which_lies_over_it(stones: int, heap: list[str]) -> None:
    """As today's picture has it."""
    drawn = drawn_with(stones)
    at = drawn.index("opened_birch")
    assert ["under" if n < at else "over" for n, piece in enumerate(drawn) if piece == "opened_stones"] == heap
