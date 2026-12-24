"""Wet wood is darker wood: the film is the drying rail's own pixels, darkened, in each state the rail has, and it is shown
only while the rail is."""
import random
from pathlib import Path

import pytest
from PIL import Image

from ashfall_app.design import parse
from ashfall_app.design.conditions import Fact, Name, Value
from ashfall_app.design.evaluate import holds
from tests.scene.pieces.blank import build
from tests.scene.pieces.test_pieces_scenes import records, rows

FILMS = {"bare": "film", "drying": "film_drying"}


def speckled(rel: str) -> Image.Image:
    """A sheet with clear holes all over it, so that a filled box can't pass for a shape cut from it."""
    rng = random.Random(1)
    pixels = b"".join(bytes((rng.randrange(60, 250), 120, 60, rng.choice((0, 255)))) for _ in range(512 * 512))
    return Image.frombytes("RGBA", (512, 512), pixels)


def test_the_film_darkens_the_rails_own_pixels_and_no_other(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(build.kit, "load", speckled)
    book, table = build.recipes(), {r["id"]: r for r in build.rows()}
    build.write(tmp_path, table, ["opened_drying", "wet_wood"], book, tmp_path)
    for under, over in FILMS.items():
        wood = Image.open(tmp_path / "opened_drying" / f"{under}.png").convert("RGBA")
        wet = Image.open(tmp_path / "wet_wood" / f"{over}.png").convert("RGBA")
        assert wet.size == wood.size, over
        assert wet.getchannel("A").tobytes() == wood.getchannel("A").tobytes(), over
        dry, dark = wood.tobytes(), wet.tobytes()
        drawn = [i for i in range(0, len(dry), 4) if dry[i + 3]]
        assert drawn and all(sum(dark[i:i + 3]) < sum(dry[i:i + 3]) for i in drawn), over


def shown(key: str, side: str, facts: dict[Name, Value]) -> str | None:
    row = next(r for r in rows() if r["record"] == key)
    cases = row[side]
    return next(c["state"] for c in cases if holds(parse.parse(c["when"]), lambda name: facts.get(name, 0)))


@pytest.mark.parametrize("side", ["day", "night"])
@pytest.mark.parametrize(("laid", "running"), [(0, False), (1, False), (3, False), (0, True), (2, True)])
def test_the_film_is_of_the_state_the_rail_is_in_and_there_is_none_without_a_rail(side: str, laid: int, running: bool) -> None:
    facts: dict[Name, Value] = {(Fact.STAGE, "lay_to_dry"): laid, (Fact.STATE, "lay_to_dry_running"): running}
    drawn = holds(parse.parse(records()["i-0/drying_rail"]["when"]), lambda name: facts.get(name, 0))
    assert shown("i-2/wet_wood", side, facts) == (FILMS[str(shown("i-0/drying_rail", side, facts))] if drawn else None)
