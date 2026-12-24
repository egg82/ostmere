"""What the opening built is still drawn after it (ruling 527): a row of carried.jsonl names a scene record under `outlives`."""
import json
import tomllib
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import replace
from functools import cache
from pathlib import Path

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.compile.build import compile_found
from ashfall_app.design.compile.checks_names import names
from ashfall_app.design.conditions import ALWAYS, Not
from ashfall_app.design.ids import BeatId, PlaceId, StateId
from ashfall_app.economy.state import CardState
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import advance
from ashfall_app.game.drawn import Layer, Light, PieceView
from ashfall_app.game.joint import facts_of, settled
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save
from ashfall_app.game.town import picture
from ashfall_app.game.town.pieces import drawn_as, shown, spot_of
from ashfall_app.story.state import Since
from tests.design.design_sheets import compiled
from tests.design.opening.opening_sheets import first_two, rows
from tests.game.opening.test_handover import before, made, over

ROOT = Path(__file__).resolve().parents[5]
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


def put_so(save: Save, *seen: str, stages: Mapping[str, int] | None = None, states: Mapping[str, bool | str] | None = None) -> Save:
    """The save with these scenes seen, stages finished and states set."""
    cards = {**save.economy.cards, **{CardId(c): CardState(stage=n) for c, n in (stages or {}).items()}}
    story = replace(save.story, seen={**save.story.seen, **{BeatId(b): Since(0, 1) for b in seen}},
                    states={**save.story.states, **{StateId(s): v for s, v in (states or {}).items()}})
    return replace(save, economy=replace(save.economy, cards=cards), story=story)


def fire_lights(save: Save, light: Light) -> list[PieceView]:
    got = picture(compiled(), facts_of(save, compiled(), Seam()), PlaceId("town"), light)
    assert got is not None
    return [p for p in got.pieces if p.piece == "fire_light"]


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


@pytest.mark.parametrize("light", [Light.DARK, Light.DAY, Light.NIGHT])
def test_the_ground_is_worn_once_the_opening_has_ended_and_ever_after(light: Light) -> None:
    was = before("base")
    now = over(was)
    later = put_so(now, "K3", "B5", "B16")
    assert [("worn_ground" in drawn(save, compiled(), light)) for save in (was, now, later)] == [False, True, True]


@pytest.mark.parametrize("light", [Light.DARK, Light.DAY, Light.NIGHT])
def test_the_fire_is_the_same_over_the_hand_over(light: Light) -> None:
    was = put_so(before("base"), stages={"ring_it": 1, "strike_fire": 1})
    seen = [picture(compiled(), facts_of(save, compiled(), Seam()), PlaceId("town"), light) for save in (was, over(was))]
    fires = [[p for p in got.pieces if p.piece == "opened_fire"] for got in seen if got is not None]
    assert fires[0] and fires[0] == fires[1]


@pytest.mark.parametrize("light", [Light.DARK, Light.DAY, Light.NIGHT])
def test_the_bare_earth_round_the_fire_stays_over_the_hand_over_and_under_the_hearth(light: Light) -> None:
    """The opening's own drawing of it ends; the worn ground's has the same earth in it, over the paths."""
    recipes = tomllib.loads((ROOT / "tools/scene/pieces/recipes/todays.toml").read_text())
    drawings = {piece: [layer.strip() for layer in recipes[piece][state]["today"].split("|")]
                for piece, state in (("opened_ground", "bare"), ("worn_ground", "paths"))}
    was = put_so(before("base"), stages={"clear_spot": 2})
    now = over(was)
    saves = (was, now, put_so(now, stages={"clay_hearth": 1}), put_so(now, stages={"clay_hearth": 3}))
    grounds = [[piece for piece in drawn(save, compiled(), light) if piece in drawings] for save in saves]
    assert grounds == [["opened_ground"], ["worn_ground"], ["worn_ground"], ["worn_ground"]]
    assert {drawings[piece][-1] for (piece,) in grounds} == {"day_one.dayone_pieces.cleared"}


@pytest.mark.parametrize("light", [Light.DAY, Light.NIGHT])
def test_there_is_one_fire_and_the_hearth_has_it_once_it_is_begun(light: Light) -> None:
    now = over(put_so(before("base"), stages={"ring_it": 1, "strike_fire": 1}))
    seen = [picture(compiled(), facts_of(put_so(now, stages={"clay_hearth": n}), compiled(), Seam()), PlaceId("town"), light) for n in range(4)]
    fires = [[(p.piece, p.state) for p in got.pieces if p.layer is Layer.FLAME] for got in seen if got is not None]
    assert fires == [[("opened_fire", "flames")], *([("clay_hearth", f"flames_{n}")] for n in (1, 2, 3))]
    assert "opened_fire" not in drawn(put_so(now, stages={"clay_hearth": 1}), compiled(), light)


@pytest.mark.parametrize("backed", [0, 1])
@pytest.mark.parametrize("light", [*Light])
def test_the_fires_light_is_the_same_over_the_hand_over(light: Light, backed: int) -> None:
    was = put_so(before("base"), stages={"ring_it": 1, "strike_fire": 1, "evening": 1, "build_fireback": backed})
    lights = [fire_lights(save, light) for save in (was, over(was))]
    assert len(lights[0]) == 1 and lights[0] == lights[1]


@pytest.mark.parametrize("light", [*Light])
def test_the_light_has_the_firebacks_shadow_for_as_long_as_the_fireback_stands(light: Light) -> None:
    lit = put_so(before("base"), stages={"ring_it": 1, "strike_fire": 1})
    bare, backed = (over(put_so(lit, stages={"build_fireback": n})) for n in (0, 1))
    assert len(fire_lights(bare, light)) == 1 and fire_lights(bare, light) != fire_lights(backed, light)
    for n in (1, 2, 3):
        hearth, without = (put_so(save, stages={"clay_hearth": n}) for save in (backed, bare))
        assert "opened_fireback" in drawn(hearth, compiled(), light) and fire_lights(hearth, light) == fire_lights(backed, light)
        assert "opened_fireback" not in drawn(without, compiled(), light) and fire_lights(without, light) == fire_lights(bare, light)
    late = put_so(backed, stages={"clay_hearth": 3})
    late = replace(late, story=replace(late.story, opened=frozenset(s.id for s in compiled().stretches)))
    assert "opened_fireback" in drawn(late, compiled(), light) and fire_lights(late, light) == fire_lights(backed, light)
    apart = put_so(late, "clay_out")
    assert "opened_fireback" not in drawn(apart, compiled(), light) and fire_lights(apart, light) == []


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


BUILT = {"larder": "build_larder", "smoke_rack": "build_smoke_rack", "lean_to": "build_lean_to", "shelter": "build_shelter",
         "woodstack": "build_woodstack", "fireback": "build_fireback", "stool": "make_stool", "drying_rail": "lay_to_dry",
         "snares": "set_snare"}
"""Each record that is carried, and the card that builds it."""
PIECE = {"larder": "opened_larder", "smoke_rack": "opened_rack", "lean_to": "opened_lean_to", "shelter": "opened_shelter",
         "woodstack": "opened_woodstack", "fireback": "opened_fireback", "stool": "opened_stool", "drying_rail": "opened_drying",
         "snares": "opened_snares"}


def ended(save: Save, name: str) -> Save | None:
    """The save as ruling 527 says this one goes. None: it never does."""
    match name:
        case "larder": return put_so(save, states={"larder_burned": True})
        case "smoke_rack": return put_so(save, "B5")
        case "lean_to": return put_so(save, "map_sheet")
        case "shelter": return put_so(save, "B16")
        case "fireback": return put_so(save, "clay_out")
        case "stool": return put_so(save, states={"edward_is": "town"})
        case "drying_rail": return put_so(save, states={"mary_digs": "stone"})
        case "snares": return put_so(save, "WA1")
        case _: return None


def test_the_rows_are_those_of_the_ruling() -> None:
    drawn_after = {r["id"] for r in rows("carried") if r["keeps"] == "outlives"} & {r["id"] for r in rows("scene")}
    assert drawn_after == {*BUILT, "worn_ground", "birch"}


@pytest.mark.parametrize("name", BUILT)
def test_each_stands_before_and_after_the_hand_over_and_goes_at_its_until(name: str) -> None:
    book, was = compiled(), put_so(before("base"), stages={BUILT[name]: 1})
    now = over(was)
    assert PIECE[name] in drawn(was, book) and PIECE[name] in drawn(now, book)
    gone = ended(now, name)
    assert gone is None or PIECE[name] not in drawn(gone, book)


@pytest.mark.parametrize("name", BUILT)
def test_what_was_never_built_isnt_drawn_after_it(name: str) -> None:
    assert PIECE[name] not in drawn(over(put_so(before("base"), stages={BUILT[name]: 0})), compiled())


def test_the_felled_birch_lies_over_the_hand_over_until_its_until() -> None:
    """It is no card's: the scene that the first cut tells is what the save keeps of it."""
    was = put_so(before("base"), "t_stack")
    now = over(was)
    assert ["opened_birch" in drawn(save, compiled()) for save in (was, now, put_so(now, "Z1"))] == [True, True, False]


def test_the_woodstack_never_goes() -> None:
    now = over(put_so(before("base"), stages={"build_woodstack": 1}))
    row = next(r for r in compiled().carried if r.id == "woodstack")
    assert row.until == Not(ALWAYS)
    assert "opened_woodstack" in drawn(put_so(now, *compiled().beats), compiled())


APART = {"clay_hearth": {"worn_ground", "fireback", "i-1/camp_fire", "i-1/ground_glow", "hearth_light"}}
"""By spot, the records that are drawn at it together and are different things. Two at a spot that aren't here are one thing twice."""


def at_start(stretch: str) -> Save:
    """All that is carried is built, and the stretch has just opened."""
    now = over(put_so(before("base"), stages=dict.fromkeys(BUILT.values(), 1) | {"ring_it": 1, "strike_fire": 1}))
    opened = settled(now if stretch == "i-1" else put_so(now, "B5"), compiled(), Seam())
    assert max(opened.story.opened) == stretch
    return opened


@pytest.mark.parametrize("side", ["day", "night"])
@pytest.mark.parametrize("stretch", ["i-1", "i-2"])
def test_nothing_is_drawn_twice_as_a_stretch_starts(stretch: str, side: str) -> None:
    book, by_kind = compiled(), {k: [s for s in compiled().screens if s.kind == k] for k in ("scene", "scenes")}
    facts, at = facts_of(at_start(stretch), book, Seam()), defaultdict[str | None, set[str]](set)
    for name, record in shown(facts, side, drawn_as(by_kind["scene"], by_kind["scenes"])).items():
        at[spot_of(record, facts, None)].add(name)
    assert set(BUILT) - ({"smoke_rack"} if stretch == "i-2" else set()) <= set().union(*at.values())
    assert {spot: names for spot, names in at.items() if len(names) > 1 and not names <= APART.get(str(spot), set())} == {}


def test_there_is_one_rack_whatever_has_become_of_it() -> None:
    """i-2's own rack is drawn whole, so the opening's goes as i-2 opens (ruling 533)."""
    now = at_start("i-2")
    saves = (at_start("i-1"), now, put_so(now, "B7"), put_so(now, "B7", stages={"fill_rack": 1}))
    racks = [[p for p in drawn(save, compiled()) if p in ("opened_rack", "smoking_rack")] for save in saves]
    assert racks == [["opened_rack"], ["smoking_rack"], ["smoking_rack"], ["smoking_rack"]]
