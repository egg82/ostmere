"""tools/scene/pieces: the builder on made-up images of a few pixels, and every building and prop row accounted for.
No bought art is needed or read."""
import importlib
import json
import re
import sys
from pathlib import Path

import pytest
from PIL import Image

SCENE = Path(__file__).resolve().parents[4] / "tools" / "scene"
sys.path.insert(0, str(SCENE))
from day_three import daythree_made   # tools/scene, on the path from the line above
from pieces import build, today
from pieces.forms import FORMS
from pieces.dress import OPS
from pieces.palette import INKS
from pieces.recipe import SHAPES, drawing, layer, states, words_for

RED, BLUE = (200, 20, 20, 255), (20, 20, 200, 255)


@pytest.fixture
def packs(tmp_path: Path) -> Path:
    """One pack of one 4x2 sheet: red on its left half, blue on its right."""
    img = Image.new("RGBA", (4, 2), RED)
    img.paste(BLUE, (2, 0, 4, 2))
    (tmp_path / "tiny").mkdir()
    img.save(tmp_path / "tiny/sheet.png")
    return tmp_path


def row(piece: str, box: list[int]) -> build.Row:
    return {"id": piece, "kind": "prop", "from": "made", "pack": "tiny", "file": "sheet.png", "box": box}


def test_a_piece_is_cut_stacked_and_written_at_the_scenes_scale(packs: Path, tmp_path: Path):
    table = {"a": row("a", [0, 0, 2, 2]), "b": row("b", [2, 0, 2, 2])}
    book: dict[str, build.Recipe] = {"a": {"whole": "1"}, "b": {"_step": "1", "pair": ["_step", "a.whole | at 3 0"]}}
    out = tmp_path / "out"
    made = build.write(out, table, build.in_order(["b"], book), book, packs)
    assert made["b"]["states"] == {"pair": {"file": "b/pair.png", "size": [10, 4]}}, "a step is not written out"
    img = Image.open(out / "b/pair.png")
    assert [img.getpixel((x, 0)) for x in (0, 4, 6)] == [BLUE, (0, 0, 0, 0), RED]


def test_the_digest_follows_the_sheet(packs: Path, tmp_path: Path):
    table, book = {"a": row("a", [0, 0, 2, 2])}, {"a": build.Recipe(whole="1")}

    def digest() -> str:
        return build.write(tmp_path / "out", table, ["a"], book, packs)["a"]["digest"]
    first = digest()
    assert digest() == first
    Image.new("RGBA", (4, 2), BLUE).save(packs / "tiny/sheet.png")
    assert digest() != first


def test_a_box_off_the_sheet_is_refused(packs: Path):
    with pytest.raises(ValueError, match="outside"):
        build.cut(row("a", [3, 0, 2, 2]), packs)


def test_a_layer_placed_past_the_corner_moves_it(packs: Path):
    part = build.cut(row("a", [0, 0, 2, 2]), packs)
    made = states({"s": ["1", "1 | swap red iron | at -2 0"]}, [part], {})["s"]
    assert made.size == (4, 2) and made.getpixel((2, 0)) == RED


def test_a_drawing_is_its_letters_and_must_be_square_cornered():
    img = drawing({"rows": "a. .b", "a": "black", "b": "white"})
    assert [img.getpixel((x, y)) for x, y in ((0, 0), (1, 0), (1, 1))] == [(*INKS["black"], 255), (0, 0, 0, 0), (*INKS["white"], 255)]
    with pytest.raises(ValueError, match="differ in length"):
        drawing({"rows": "a ab", "a": "black", "b": "white"})


def there(path: str) -> bool:
    module, _, name = path.rpartition(".")
    return callable(getattr(importlib.import_module(module), name, None))


def recipe_problems(piece: str, recipe: build.Recipe, n_parts: int, drawn: bool, book: dict[str, build.Recipe]) -> list[str]:
    """What is wrong in a recipe that can be told without the art: what a layer starts from, and its operations' words."""
    out: list[str] = []
    seen: set[str] = set()
    for name, layers in recipe.items():
        if isinstance(layers, dict):
            if "today" in layers:
                out += [f"{piece}/{name}: today's code has no {t.split()[0]}" for t in re.split(r"[|+]", layers["today"]) if not there(t.split()[0])]
            else:
                drawing(layers)
            seen.add(name)
            continue
        for text in [layers] if isinstance(layers, str) else layers:
            first, *steps = [s.split() for s in text.split("|")]
            other, _, state = first[0].rpartition(".")
            if first[0] in SHAPES:
                layer(" ".join(first), lambda _: Image.new("RGBA", (1, 1)))
            elif first[0] == "made":
                out += [] if len(first) == 2 else [f"{piece}/{name}: made wants one name"]
            elif first[0].isdigit():
                out += [] if 1 <= int(first[0]) <= n_parts else [f"{piece}/{name}: no part {first[0]}"]
            elif other:
                out += [] if state in book.get(other, {}) else [f"{piece}/{name}: no state {first[0]}"]
            elif first[0] not in seen and not drawn:
                out.append(f"{piece}/{name}: {first[0]} is not an earlier state")
            for op, *words in steps:
                if op not in ("at", "lit", "unlit"):
                    words_for(OPS[op], words)
        seen.add(name)
    return out


def test_every_piece_has_a_recipe_or_says_why_not():
    rows, book, not_made = {r["id"]: r for r in build.rows()}, build.recipes(), build.not_made()
    assert len(rows) > 280, "the check would pass on (nearly) nothing"
    lists = {"recipe": set(book) | set(FORMS), "missing": set(not_made["missing"]), "left": set(not_made["left"]),
             "missing in the sheets": {i for i, r in rows.items() if r["from"] == "missing"}}
    unknown = {name: ids - set(rows) for name, ids in lists.items()}
    assert not any(unknown.values()), unknown
    held = {i: [name for name, ids in lists.items() if i in ids] for i in rows}
    assert {i: h for i, h in held.items() if len(h) != 1} == {}, "each piece is in exactly one"


def test_every_recipe_can_be_followed():
    rows, book = {r["id"]: r for r in build.rows()}, build.recipes()
    wrong = [x for i, recipe in book.items() for x in recipe_problems(i, recipe, len(build.parts(rows[i])), i in FORMS, book)]
    assert not wrong, "\n".join(wrong)


def test_planted_faults_in_a_recipe_are_caught():
    assert recipe_problems("p", {"s": ["1", "3 | flip"]}, 2, False, {}) == ["p/s: no part 3"]
    assert recipe_problems("p", {"s": {"today": "draw.parts.stool | draw.parts.nosuch 1"}}, 0, False, {}) == [
        "p/s: today's code has no draw.parts.nosuch"]
    assert recipe_problems("p", {"s": "t", "t": "q.r"}, 0, False, {}) == ["p/s: t is not an earlier state", "p/t: no state q.r"]
    assert recipe_problems("p", {"s": "made wolf", "t": "made | flip"}, 0, False, {}) == ["p/t: made wants one name"]
    with pytest.raises(TypeError):
        recipe_problems("p", {"s": "1 | size 4"}, 1, False, {})
    with pytest.raises(ValueError, match="nosuch"):
        recipe_problems("p", {"s": "1 | swap red nosuch"}, 1, False, {})


def test_the_builder_refuses_to_write_inside_the_repo(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    monkeypatch.setattr(sys, "argv", ["build.py", str(build.ROOT / "art")])
    with pytest.raises(SystemExit):
        build.main()
    assert "never goes inside the repo" in capsys.readouterr().err


def test_the_manifest_lists_what_was_built(packs: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(build, "rows", lambda: [row("a", [0, 0, 2, 2])])
    monkeypatch.setattr(build, "recipes", lambda: {"a": {"whole": "1"}})
    monkeypatch.setattr(build.kit, "TF", packs)
    monkeypatch.setattr(sys, "argv", ["build.py", str(tmp_path / "out")])
    assert build.main() == 0
    manifest = json.loads((tmp_path / "out/manifest.json").read_text())
    assert list(manifest) == ["a"] and manifest["a"]["states"]["whole"]["size"] == [4, 4]


def test_what_todays_code_draws_is_called_and_stands_on_one_foot_in_every_state():
    made = {f"stage_{n}": today.scene(f"day_three.daythree_made.larder_floor {n}") for n in (1, 2, 3)}
    assert made["stage_3"].tobytes() == daythree_made.larder_floor(3).tobytes()
    left, top, right, bottom = today.box(made)
    assert today.foot(made) == [(left + right) // 2, bottom]
    for img in made.values():
        back = Image.new("RGBA", img.size)
        back.paste(img.crop((left, top, right, bottom)), (left, top))
        assert back.tobytes() == img.tobytes()
    with pytest.raises(ValueError, match="drew nothing"):
        today.box({"empty": Image.new("RGBA", (4, 4))})
