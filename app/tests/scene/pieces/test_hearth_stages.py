"""The hearth's stages (day_three/daythree_pieces.py): every course so far, round the opening's own fire. No bought art is read."""
import sys
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "tools" / "scene"))
from day_three import daythree_pieces   # tools/scene, on the path from the line above


@pytest.mark.parametrize("stages", [1, 2, 3])
def test_a_stage_is_all_the_courses_so_far_with_the_fire_between_the_far_wall_and_the_near(
        monkeypatch: pytest.MonkeyPatch, stages: int):
    """Layer k of the drawing fills the first 9 - k columns, so the columns read from the right are the layers from the back."""
    names = ["ring", *(f"far {n}" for n in range(1, stages + 1)), "flames", *(f"near {n}" for n in range(1, stages + 1)), "pot"]
    tone = {name: (20 * i + 20, 0, 0, 255) for i, name in enumerate(names)}

    def drawn(name: str) -> Image.Image:
        out = Image.new("RGBA", (9, 1))
        out.paste(tone[name], (0, 0, 9 - names.index(name), 1))
        return out

    def plain(_: str, img: Image.Image) -> Image.Image:
        return img

    def course(n: int) -> tuple[Image.Image, Image.Image]:
        return drawn(f"far {n}"), drawn(f"near {n}")
    monkeypatch.setattr(daythree_pieces, "baked", plain)
    monkeypatch.setattr(daythree_pieces, "ring", lambda: drawn("ring"))
    monkeypatch.setattr(daythree_pieces, "flames", lambda: drawn("flames"))
    monkeypatch.setattr(daythree_pieces.fire, "hearth", course)
    monkeypatch.setattr(daythree_pieces.fire, "pot", lambda: drawn("pot"))
    got = daythree_pieces.hearth(stages)
    seen = [got.getpixel((x, 0)) for x in range(8, 8 - len(names), -1)]
    assert seen == [tone[name] for name in names]
    shows = [daythree_pieces.flames_in(stages).getpixel((x, 0)) for x in range(9)]
    wall, wood = 9 - names.index("near 1"), 9 - names.index("flames")
    assert [x for x, dot in enumerate(shows) if dot[3]] == [*range(wall, wood)] and shows[wall] == tone["flames"]
