"""tools/scene/pieces: people's poses and the drawn effects, on a made-up walking sheet. No bought art is needed or read."""
import sys
from pathlib import Path

import pytest
from PIL import Image, ImageDraw, ImageStat

SCENE = Path(__file__).resolve().parents[4] / "tools" / "scene"
sys.path.insert(0, str(SCENE))
from pieces import build, figures, things   # tools/scene, on the path from the line above
from pieces.forms import drawn, effects, frost
from pieces.palette import RAMPS
from pieces.people import beds
from pieces.recipe import States, states
from tests.scene.pieces.blank import bedroll, blank_art, stones

PUFFS = [Image.new("RGBA", size, (200, 200, 200, 255)) for size in ((9, 6), (12, 9), (14, 9))]
"""In place of `smoke.puffs`, which are cut from a pack."""
PATCH = Image.new("RGBA", (42, 34), (90, 60, 50, 255))
"""In place of `camp.burned_patch`, which is cut from a pack too."""
DRAWN = {name: draw for name, draw in effects.ALL.items() if name != "burning_stick"}


@pytest.fixture
def sheet() -> Image.Image:
    """Twelve plain figures of a head and a body, each facing in its own colour."""
    img = Image.new("RGBA", (78, 144))
    draw = ImageDraw.Draw(img)
    for f in range(4):
        for i in range(3):
            draw.rectangle((i * 26 + 7, f * 36 + 7, i * 26 + 19, f * 36 + 33), fill=(200, 60 * f, 40, 255))
    return img


def loop_faults(made: States) -> list[str]:
    """Loops with a frame missing, frames of different sizes, nothing moving, or a jump where the last meets the first."""
    out: list[str] = []
    for name in (n.removesuffix("_still") for n in made if n.endswith("_still")):
        frames = [made.get(f"{name}_{i + 1}") for i in range(drawn.FRAMES)]
        whole = [f for f in frames if f is not None]
        if len(whole) < drawn.FRAMES or len({f.size for f in whole}) > 1:
            out.append(f"{name}: frames missing or of different sizes")
            continue
        steps = [sum(a != b for a, b in zip(x.tobytes(), y.tobytes(), strict=True)) for x, y in zip(whole, whole[1:] + whole[:1], strict=True)]
        if not any(steps):
            out.append(f"{name}: does not move")
        elif steps[-1] > 1.6 * max(steps[:-1]):
            out.append(f"{name}: jumps at the end")
    return out


def brightness(img: Image.Image) -> float:
    flat = Image.new("RGBA", img.size, (0, 0, 0, 255))
    flat.alpha_composite(img)
    return ImageStat.Stat(flat.convert("L")).mean[0]


def flashes(made: States, name: str) -> int:
    """How often in one loop the whole picture gets brighter by a tenth of full light or more."""
    lights = [brightness(made[f"{name}_{i + 1}"]) for i in range(drawn.FRAMES)]
    return sum(b - a > 25 for a, b in zip(lights, lights[1:] + lights[:1], strict=True))


PACK_SMOKE = {"drag_marks", "steam", "thin_smoke"}


def smoke_sheet() -> Image.Image:
    """In place of the packs' smoke: a puff in each cell, wider in every other frame."""
    sheet = Image.new("RGBA", (192, 256))
    for col in range(4):
        for row in range(8):
            sheet.paste((90, 140, 200, 255), (col * 48 + 20, row * 32 + 8, col * 48 + 24 + 3 * (row % 2), row * 32 + 28))
    return sheet


@pytest.mark.parametrize("name", sorted(DRAWN))
def test_a_drawn_effect_loops_without_a_jump_or_a_flash(name: str, monkeypatch: pytest.MonkeyPatch):
    blank_art(monkeypatch)
    monkeypatch.setattr(frost.lay, "stones", stones)
    monkeypatch.setattr(effects.smoke, "puffs", lambda: PUFFS)
    monkeypatch.setattr(effects.camp, "burned_patch", lambda: PATCH)
    made = DRAWN[name]([smoke_sheet()] if name in PACK_SMOKE else [])
    assert made and all(img.getchannel("A").getbbox() for img in made.values()), "a state is empty"
    assert loop_faults(made) == []
    seconds = drawn.FRAMES * drawn.MS / 1000
    assert all(flashes(made, n.removesuffix("_still")) / seconds <= 3 for n in made if n.endswith("_still"))


def test_planted_faults_in_a_loop_are_caught(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(effects.smoke, "puffs", lambda: PUFFS)
    monkeypatch.setattr(effects.camp, "burned_patch", lambda: PATCH)
    made = effects.straight_smoke([])
    assert loop_faults(made) == []
    assert loop_faults({n: i for n, i in made.items() if n != "smoke_4"}) == ["smoke: frames missing or of different sizes"]
    assert loop_faults({n: made["smoke_1"] for n in made}) == ["smoke: does not move"]
    white, black = Image.new("RGBA", (4, 4), "white"), Image.new("RGBA", (4, 4), "black")
    blink = {f"b_{i + 1}": white if i % 2 else black for i in range(drawn.FRAMES)}
    assert flashes(blink, "b") / (drawn.FRAMES * drawn.MS / 1000) > 3


def test_a_person_has_every_common_pose_and_what_their_entry_asks(sheet: Image.Image, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(beds, "bedroll", bedroll)
    person: figures.Person = {"does": ["standing spear"], "wears": ["bound_foot"]}
    who = figures.Figure(sheet)
    long = things.Thing(Image.new("RGBA", (3, 60), "red"), (1, 5), "one")
    box = figures.held(who.frame("front"), long, "front").getchannel("A").getbbox()
    assert box is not None and box[3] < figures.FEET[1], "what is held is cut off at the ground"
    made = figures.common(who, "linen")
    assert {f"{f}_{i}" for f in ("front", "left", "right", "back") for i in (1, 2, 3)} <= set(made)
    assert {"asleep", "lying", "propped", "sitting_front", "crouching_left", "bending_right"} <= set(made)
    assert person["wears"][0] in build.people()["wear"]


def test_what_a_sitter_holds_rests_on_the_ground_and_mirrors_with_them(sheet: Image.Image):
    small = things.Thing(Image.new("RGBA", (4, 8), "blue"), (1, 0), "one")
    body = figures.square()
    low = {f: figures.held(body, small, f, figures.LOW["sitting"], rests=True).getchannel("A").getbbox() for f in ("left", "right")}
    left, right = low["left"], low["right"]
    assert left is not None and right is not None and left[3] - left[1] == 8, "part of it is cut off"
    assert left[0] + right[2] == 2 * figures.FEET[0] - 1, "the right-facing one is not the left one's mirror"


def test_the_feet_stay_in_the_middle(sheet: Image.Image):
    load = Image.new("RGBA", (26, 36))
    load.paste((0, 0, 255, 255), (20, 10, 26, 20))
    img = figures.finish(figures.Figure(sheet, {"_load_front": load}).frame("front", 1, True))
    row = [x for x in range(img.width) if (p := img.getpixel((x, img.height - 4))) and isinstance(p, tuple) and p[3]]
    assert abs((row[0] + row[-1]) / 2 - img.width / 2) <= 2


def people_problems(people: dict[str, figures.Person], wears: set[str], known: set[str]) -> list[str]:
    out = [f"{i}: has no sheet" for i in people if i not in known]
    for i, person in people.items():
        for how, what in (d.split() for d in person.get("does", [])):
            out += [] if how in (*figures.BODY, "walking") and what in things.table() else [f"{i}: {how} {what}"]
        out += [f"{i}: no wear {w}" for c in person.get("wears", []) for w in c.split("+") if w not in wears]
        colours = (person.get("coat", "bear"), person.get("scarf", "hide"), person.get("cover", "linen"))
        out += [f"{i}: no ramp {ramp}" for ramp in colours if ramp not in RAMPS]
    return out


def test_every_entry_in_people_can_be_followed():
    known = {i for i, recipe in build.recipes().items() if "_sheet" in recipe}
    assert len(known) > 60
    assert people_problems(build.people()["people"], set(build.people()["wear"]), known) == []


def test_planted_faults_in_people_are_caught():
    people: dict[str, figures.Person] = {"x": {"does": ["standing nosuch"], "wears": ["cape"], "coat": "mauve"}}
    assert people_problems(people, set(), set()) == ["x: has no sheet", "x: standing nosuch", "x: no wear cape", "x: no ramp mauve"]


def test_a_wear_is_put_on_every_facing(sheet: Image.Image):
    wears = {"hat": {"sheet": "cloth lead 5 12"}}
    dressed = figures.worn(figures.Figure(sheet), "hat", wears, {})
    assert all(dressed.frame(f).tobytes() != figures.Figure(sheet).frame(f).tobytes() for f in ("front", "left", "right", "back"))
    assert states({"a": "1 | soften 0"}, [sheet], {})["a"].size == sheet.size


@pytest.mark.parametrize(("who", "lined"), [("player", False), ("lucy", True)])
def test_everybody_but_the_player_has_todays_dark_line_round_them(who: str, lined: bool):
    """Today's outlined (tools/scene/day_one/dayone_poses.py) is put round the camp's people and never round the player."""
    body = Image.new("RGBA", (figures.SIDE, figures.SIDE))
    ImageDraw.Draw(body).rectangle((figures.FEET[0] - 5, figures.FEET[1] - 20, figures.FEET[0] + 4, figures.FEET[1] - 1), fill="red")
    colours = {c for _, c in build.shown_as({"id": who, "kind": "person"}, body).getcolors() or [] if isinstance(c, tuple) and c[3]}
    assert colours == {(255, 0, 0, 255), *([figures.LINE] if lined else [])}
