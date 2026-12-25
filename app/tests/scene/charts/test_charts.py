"""tools/scene/charts draws the map's sheets from the points in maps.jsonl (SC34): every ground item has its drawing, each lies
where it was drawn once the page stands it, and the same rows give the same bytes."""
import json
import sys
from pathlib import Path

import pytest
from PIL import Image

from ashfall_app.game.show.map.sheets import HIGH, WIDE

SCENE = Path(__file__).resolve().parents[4] / "tools" / "scene"
sys.path.insert(0, str(SCENE))
from charts import build   # tools/scene, on the path from the line above
from charts.hand import Hand, tooth

SMALL = (120, 100)


def strokes(seed: str) -> Image.Image:
    h = Hand(tooth(SMALL, "a"), seed)
    h.stroke([(10, 20), (90, 70)], lifts=2)
    h.rub(50, 50, 10, 8)
    return h.drawn(Image.new("RGB", SMALL, "white"))


def test_every_ground_item_of_a_sheet_has_its_drawing_and_no_other():
    assert build.sheets().keys() == build.SHEETS.keys() and build.SHEETS
    for name, sheet in build.sheets().items():
        assert [g["id"] for g in sheet["ground"]] == list(build.SHEETS[name]), "in the order they lie in"
    assert build.SIZE == (WIDE, HIGH)


def test_the_table_has_a_row_for_each_case():
    table = [row for row in map(json.loads, build.FILES.read_text().splitlines()) if row["piece"].startswith("map_")]
    assert table == build.rows() and len(table) > len(build.SHEETS["ashwood_road"])


def test_an_items_cases_are_its_points():
    assert build.cases({"id": "a", "at": [{"when": "b", "at": [1, 2]}, {"when": "always", "at": [3, 4]}]}) == [[(1, 2)], [(3, 4)]]
    assert build.cases({"id": "a", "box": [1, 2, 3, 4]}) == [[(1, 2), (3, 4)]]
    assert build.cases({"id": "a", "line": [[1, 2], [3, 4], [5, 6]]}) == [[(1, 2), (3, 4), (5, 6)]]


@pytest.mark.parametrize(("shape", "path", "left_top"), [("at", [(40, 50)], (20, 35)), ("box", [(20, 30), (61, 70)], (20, 35))])
def test_a_drawing_lies_where_it_was_drawn(shape: str, path: list[tuple[float, float]], left_top: tuple[int, int]):
    """The page puts the middle of a file's bottom edge on the foot, or an `at`'s own middle on its point."""
    sheet = Image.new("RGBA", SMALL)
    sheet.paste((1, 2, 3, 255), (20, 35, 58, 61))
    img = build.stood(sheet, shape, path)
    x, foot = 40, 50 if shape == "at" else 70
    left, top = x - img.width // 2, foot - (img.height // 2 if shape == "at" else img.height)
    assert img.width % 2 == 0 and (shape != "at" or img.height % 2 == 0), "an odd one lies between two pixels"
    box = img.getbbox()
    assert box and (left + box[0], top + box[1]) == left_top


def test_the_same_seed_gives_the_same_drawing_and_another_seed_another():
    assert strokes("a").tobytes() == strokes("a").tobytes() != strokes("b").tobytes()


def test_every_sheet_has_a_hide_to_be_drawn_on():
    assert build.BARE.keys() == build.SHEETS.keys()


def test_a_road_that_runs_off_the_hide_is_cut_at_its_edge():
    hide = Image.new("RGBA", SMALL)
    hide.paste((200, 190, 160, 255), (30, 0, 120, 100))
    off: list[int] = []
    for trimmed in (False, True):
        h = Hand(tooth(SMALL, "a"), "a")
        h.trimmed = trimmed
        h.stroke([(5, 50), (90, 50)], 8, 1)
        box = h.drawn(hide).getbbox()
        assert box
        off.append(box[0])
    assert off[0] < 10 and off[1] == 30


def test_a_second_hide_covers_what_was_there_and_is_drawn_on_in_its_turn():
    first, second = Image.new("RGBA", SMALL, (200, 190, 160, 255)), Image.new("RGBA", SMALL)
    second.paste((90, 100, 110, 255), (0, 0, 120, 50))
    over, mark = Hand(tooth(SMALL, "a"), "a"), Hand(tooth(SMALL, "a"), "b")
    over.lay(second)
    assert over.drawn(first).getpixel((60, 20)) == (90, 100, 110, 255)
    mark.on = second
    mark.rub(60, 20, 12, 8)
    assert mark.drawn(first).convert("RGB").getpixel((60, 20)) == (90, 100, 110)


def test_nothing_is_written_inside_the_repo(capsys: pytest.CaptureFixture[str]):
    assert build.main([str(build.ROOT / "art")]) == 1
    assert not (build.ROOT / "art").exists()
