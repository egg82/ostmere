"""What the opening built is still drawn after it (ruling 527): a row of carried.jsonl names a scene record under `outlives`."""
import json
from collections.abc import Mapping
from dataclasses import replace
from functools import cache

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.build import compile_found
from ashfall_app.design.compile.checks_names import names
from ashfall_app.design.ids import BeatId, PlaceId, StateId
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import advance
from ashfall_app.game.drawn import Light
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.town import picture
from ashfall_app.story.state import Since
from tests.design.opening.opening_sheets import first_two
from tests.game.opening.test_handover import before, made, over

LARDER = {"keeps": "outlives", "id": "larder", "until": "stage:clay_hearth>=1"}
"""The scenario's own row, in place of the sheet's: its `until` is one that this test can start and stop."""


def with_row(row: Mapping[str, str]) -> tuple[Catalogue, tuple[str, ...]]:
    found = first_two()
    path = "i-0/carried.jsonl"
    kept = [line for line in found[path].splitlines() if json.loads(line)["id"] != "larder"]
    return compile_found(found | {path: "\n".join((*kept, json.dumps(row)))})


@cache
def with_larder() -> Catalogue:
    return with_row(LARDER)[0]


def drawn(save: Save, book: Catalogue, light: Light = Light.DAY) -> list[str]:
    """The pieces in the town's picture."""
    got = picture(book, facts_of(save, book, Seam()), PlaceId("town"), light)
    assert got is not None and got.pieces
    return [p.piece for p in got.pieces]


def put_so(save: Save, *seen: str, stages: Mapping[str, int] | None = None, states: Mapping[str, bool] | None = None) -> Save:
    """The save with these scenes seen, stages finished and states set."""
    cards = {**save.economy.cards, **{CardId(c): CardState(stage=n) for c, n in (stages or {}).items()}}
    story = replace(save.story, seen={**save.story.seen, **{BeatId(b): Since(0, 1) for b in seen}},
                    states={**save.story.states, **{StateId(s): v for s, v in (states or {}).items()}})
    return replace(save, economy=replace(save.economy, cards=cards), story=story)


@pytest.mark.parametrize("light", [Light.DAY, Light.NIGHT])
def test_what_was_built_stands_over_the_hand_over_until_its_until_holds_and_again_if_that_stops(light: Light) -> None:
    book = with_larder()
    was = put_so(before("base"), stages={"build_larder": 1})
    now = over(was)
    later = advance(now, made(), now.economy.time + 1).save
    assert [("opened_larder" in drawn(save, book, light)) for save in (was, now, later)] == [True, True, True]
    built = put_so(later, stages={"clay_hearth": 1})
    assert "opened_larder" not in drawn(built, book, light)
    assert "opened_larder" in drawn(put_so(built, stages={"clay_hearth": 0}), book, light)


def test_a_scene_record_that_no_row_names_ends_with_the_opening() -> None:
    was = put_so(before("base"), stages={"ring_it": 1})
    fire = [r for r in with_larder().screens if r.kind == "scene" and r.id == "i-0/camp_fire"]
    assert [facts_of(save, with_larder(), Seam()).holds(fire[0].when) for save in (was, over(was))] == [True, False]


@pytest.mark.parametrize("name", ["gone", "track"])
def test_a_row_that_names_no_scene_record_of_its_own_stretch_is_refused(name: str) -> None:
    """`track` is a scene record of i-1's."""
    assert f"i-0/{name}: carries what isn't there: '{name}'" in with_row(LARDER | {"id": name})[1]


def test_a_row_whose_until_cant_be_read_is_refused() -> None:
    with pytest.raises(ValueError, match="ends too soon"):
        with_row(LARDER | {"until": "seen:B5 &"})
    book, _ = with_row(LARDER | {"until": "seen:nothing"})
    assert "i-0/carried/larder: reads seen:nothing, which isn't there" in list(names(book))


def test_the_until_of_a_scene_records_row_may_read_a_later_stretch() -> None:
    assert [p for p in names(with_larder()) if "larder" in p and "clay_hearth" in p] == []
