"""The town's frost: over its open ground, under everybody, and bare round what is warm. No bought art is needed or read."""
import json

import pytest
from PIL import Image

from tests.scene.pieces.blank import build, stones
from pieces.forms import effects, frost   # tools/scene, on the path blank puts it on

SPOTS = {s["id"]: s for s in map(json.loads, (build.ROOT / "content/reset/sheets/spots.jsonl").read_text().splitlines()) if "id" in s}
ROWS = {r["record"]: r for r in map(json.loads, (build.HERE / "scenes.jsonl").read_text().splitlines()) if "record" in r}
WARM = {"ring": "warm_stone", "ground": "clay_hearth"}


@pytest.fixture(scope="module")
def made() -> dict[str, Image.Image]:
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(frost.lay, "stones", stones)
        return effects.frost_and_rime([])


def share(img: Image.Image, box: tuple[int, int, int, int]) -> float:
    dots = img.crop(box).getchannel("A").tobytes()
    return sum(a > 0 for a in dots) / len(dots)


@pytest.mark.parametrize("state", WARM)
def test_it_is_bare_round_what_is_warm_and_the_ring_is_no_band(made: dict[str, Image.Image], state: str) -> None:
    left, top, right, bottom = (n // 2 for n in SPOTS[WARM[state]]["box"])
    x, y = (left + right) // 2, (top + bottom) // 2
    assert share(made[state], (x - 28, y - 16, x + 28, y + 16)) == 0
    assert 0 < share(made[state], (x - 40, y + 36, x + 40, y + 50)) < 0.25


@pytest.mark.parametrize("state", WARM)
def test_it_covers_the_open_ground_with_no_side_to_be_seen(made: dict[str, Image.Image], state: str) -> None:
    img = made[state]
    assert img.size == frost.SIZE
    for x in (0, 160, 240, 320, 360):
        assert 0.01 < share(img, (x, 170, x + 40, 224)) < 0.25
    assert share(img, (0, 0, 480, 70)) == 0, "over the sky"
    assert share(img, (420, 150, 428, 210)) == 0, "over the stream"


@pytest.mark.parametrize("record", ["i-5/rime", "i-5/night_frost"])
def test_it_lies_under_everybody_and_fills_the_picture(record: str) -> None:
    row = ROWS[record]
    assert row["layer"] == "ground"
    assert row["foot"] == [frost.SIZE[0], frost.SIZE[1] * 2]
