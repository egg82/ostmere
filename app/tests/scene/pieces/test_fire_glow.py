"""A fire's light of several lights is one picture, which the page screens once: over any ground it has to show what
today's page shows, screening each light in turn (tools/scene/build.py). The lights are drawn in code; no art is read."""
import sys
import tomllib
from pathlib import Path

import pytest
from PIL import Image, ImageChops

SCENE = Path(__file__).resolve().parents[4] / "tools" / "scene"
sys.path.insert(0, str(SCENE))
from frame.grades import screen   # tools/scene, on the path from the line above
from pieces import today

STATES: dict[str, dict[str, str]] = tomllib.loads((SCENE / "pieces/recipes/todays.toml").read_text())["fire_light"]
STRENGTHS = {"fire": (0.55,), "backed": (0.55, 0.25), "evening": (0.55, 0.7), "evening_backed": (0.55, 0.25, 0.7)}
"""Each state's lights, from tools/scene/build.py's three `firelight` layers."""


def test_every_state_of_the_fires_light_is_looked_at():
    assert set(STATES) == set(STRENGTHS)


@pytest.mark.parametrize("state", sorted(STRENGTHS))
@pytest.mark.parametrize("ground", [(0, 0, 0), (40, 44, 70), (150, 120, 90)])
def test_one_picture_lights_the_ground_as_its_lights_do_in_turn(state: str, ground: tuple[int, int, int]):
    one = today.scene(STATES[state]["today"])
    under = Image.new("RGBA", one.size, (*ground, 255))
    in_turn = under
    for strength in STRENGTHS[state]:
        in_turn = screen(in_turn, today.layer(f"draw.parts.firelight {strength}"))
    off = ImageChops.difference(screen(under, one).convert("RGB"), in_turn.convert("RGB"))
    assert max(high for _, high in off.getextrema()) <= 2   # two rounds in 8 bits
