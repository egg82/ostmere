"""Wet wood is darker wood: the film is the standing wall's own pixels, darkened, for each state of each wall."""
import random
from pathlib import Path

import pytest
from PIL import Image

from tests.scene.pieces.blank import build

FILMS = {("opened_drying", "bare"): "film", ("opened_drying", "drying"): "film_drying", ("short_drying_wall", "short"): "film_short"}


def speckled(rel: str) -> Image.Image:
    """A sheet with clear holes all over it, so that a filled box can't pass for a shape cut from it."""
    rng = random.Random(1)
    pixels = b"".join(bytes((rng.randrange(60, 250), 120, 60, rng.choice((0, 255)))) for _ in range(512 * 512))
    return Image.frombytes("RGBA", (512, 512), pixels)


def test_the_film_darkens_the_walls_own_pixels_and_no_other(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(build.kit, "load", speckled)
    book, table = build.recipes(), {r["id"]: r for r in build.rows()}
    build.write(tmp_path, table, ["opened_drying", "short_drying_wall", "wet_wood"], book, tmp_path)
    for (wall, under), over in FILMS.items():
        wood = Image.open(tmp_path / wall / f"{under}.png").convert("RGBA")
        wet = Image.open(tmp_path / "wet_wood" / f"{over}.png").convert("RGBA")
        aside, above = wet.width - wood.width, wet.height - wood.height
        assert aside >= 0 and aside % 2 == 0 and above >= 0, over
        under_wood = wet.crop((aside // 2, above, aside // 2 + wood.width, wet.height))   # a piece stands by its bottom middle
        assert under_wood.getchannel("A").tobytes() == wood.getchannel("A").tobytes(), over
        assert sum(wet.getchannel("A").tobytes()) == sum(wood.getchannel("A").tobytes()), over
        dry, dark = wood.tobytes(), under_wood.tobytes()
        drawn = [i for i in range(0, len(dry), 4) if dry[i + 3]]
        assert drawn and all(sum(dark[i:i + 3]) < sum(dry[i:i + 3]) for i in drawn), over
