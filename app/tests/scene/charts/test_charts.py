"""tools/scene/charts draws the map's sheets from the points in maps.jsonl (SC34): every ground item has its drawing, each lies
where it was drawn once the page stands it, and the same rows give the same bytes."""
import hashlib
import json
import math
import sys
from pathlib import Path

import pytest
from PIL import Image

from ashfall_app.game.show.map.sheets import HIGH, WIDE

SCENE = Path(__file__).resolve().parents[4] / "tools" / "scene"
sys.path.insert(0, str(SCENE))
from charts import build   # tools/scene, on the path from the line above
from charts.hand import CHARCOAL, FADED, INK, Hand, tooth
from charts.paper import paper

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


def test_every_sheet_of_the_map_is_drawn():
    every = [json.loads(line)["id"] for line in (build.ROOT / "content/reset/sheets/maps.jsonl").read_text().splitlines()]
    assert every and sorted(every) == sorted(build.SHEETS)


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


HELD = {"stick": "86ff9a6ed0b5f55f", "ink": "d8f815c535a59c7e"}
"""One mark in each stick and ink the finished sheets are drawn with: their files are on the volume, so a change here would
part them from what draws them."""


@pytest.mark.parametrize("name", ["stick", "ink"])
def test_what_drew_the_finished_sheets_still_draws_the_same(name: str):
    h = Hand(tooth(SMALL, "a"), "a")
    h.rub(50, 50, 10, 8)
    h.stroke([(10, 20), (90, 70)], lifts=2, colour=INK if name == "ink" else CHARCOAL)
    assert hashlib.sha256(h.drawn(Image.new("RGB", SMALL, "white")).tobytes()).hexdigest()[:16] == HELD[name]


def test_paper_is_a_sheet_with_an_edge_and_no_nail_in_it():
    """A nail is the one thing on a hide that is grey: old paper is brown all over."""
    size = (240, 208)
    sheet = paper(size, "a")
    assert sheet.size == size and sheet.tobytes() == paper(size, "a").tobytes() != paper(size, "b").tobytes()
    assert [sheet.getchannel("A").getpixel(at) for at in ((0, 0), (120, 104))] == [0, 255]

    def grey(img: Image.Image) -> int:
        dots = zip(*(band.tobytes() for band in img.split()), strict=True)
        return sum(1 for red, _, blue, seen in dots if seen == 255 and red - blue < 14)
    assert grey(sheet) == 0 < grey(build.BARE["ashwood_road"](size, "a"))


def test_faded_ink_runs_into_the_sheet_as_ink_does():
    took: list[bytes] = []
    for colour in (INK, FADED):
        h = Hand(tooth(SMALL, "a"), "a")
        h.stroke([(10, 50), (110, 50)], 8, colour=colour)
        took.append(h.drawn(Image.new("RGBA", SMALL, "white")).getchannel("A").tobytes())
    assert took[0] == took[1]


def test_the_lamp_houses_light_is_seen_round_the_mark_that_lies_on_it():
    """The place's dot, 14 px on a phone 360 wide (places/map.ts), covers 19 px of the sheet each way from its window."""
    lamp = next(g for g in build.sheets()["whole_land"]["ground"] if g["id"] == "house_lamp")
    img = build.draw("whole_land", lamp, 1, tooth(build.SIZE, "whole_land"), build.BARE["whole_land"](build.SIZE, "whole_land"))
    x, y, past = img.width // 2, img.height // 2, 22
    alpha = img.getchannel("A").tobytes()
    seen = [alpha[b * img.width + a] for a, b in ((x - past, y), (x + past, y), (x, y - past))]
    assert min(seen) > 60, seen


def painted(sheet: str, item_id: str, step: int) -> list[tuple[int, int]]:
    """Where a box's drawing lies on its sheet, every `step`th pixel each way."""
    item = next(g for g in build.sheets()[sheet]["ground"] if g["id"] == item_id)
    img = build.draw(sheet, item, 1, tooth(build.SIZE, sheet), build.BARE[sheet](build.SIZE, sheet))
    (left, _), (right, foot) = build.cases(item)[0]
    x0, y0 = int(left + right) // 2 - img.width // 2, int(foot) - img.height
    return [(x0 + i % img.width, y0 + i // img.width) for i, a in enumerate(img.getchannel("A").tobytes())
            if a > 120 and not i % img.width % step and not i // img.width % step]


@pytest.mark.parametrize("street", ["stamp", "water", "lens", "row"])
def test_the_steam_lies_in_a_line_round_its_own_street_25_px_outside_the_chalk(street: str):
    chalk, dots = painted("city", f"{street}_warm", 3), painted("city", f"steam_{street}", 3)
    off = sorted(min(math.dist(dot, spot) for spot in chalk) for dot in dots)
    # a dot is 6 px across, so its near side is 3 px inside its line; the chalk is ragged, and lifted on the quay row for its name
    assert dots and off[0] >= 16 and 21 <= off[len(off) // 2] <= 28 and off[-1] <= 42, (off[0], off[len(off) // 2], off[-1])
    for axis in (0, 1):
        for end, out in ((min, -1), (max, 1)):
            past = (end(d[axis] for d in dots) - end(c[axis] for c in chalk)) * out
            assert 20 <= past <= 31, ("it goes round every side", axis, out, past)
