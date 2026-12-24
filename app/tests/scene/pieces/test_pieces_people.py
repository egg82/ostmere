"""tools/scene/pieces: people's poses and the drawn effects, on a made-up walking sheet. No bought art is needed or read."""
import sys
from pathlib import Path

import pytest
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageStat

SCENE = Path(__file__).resolve().parents[4] / "tools" / "scene"
sys.path.insert(0, str(SCENE))
from draw import kit, props   # tools/scene, on the path from the line above
from pieces import build, figures, things
from pieces.forms import drawn, effects
from pieces.palette import RAMPS
from pieces.recipe import States, states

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


@pytest.mark.parametrize("name", sorted(DRAWN))
def test_a_drawn_effect_loops_without_a_jump_or_a_flash(name: str):
    made = DRAWN[name]([])
    assert made and all(img.getchannel("A").getbbox() for img in made.values()), "a state is empty"
    assert loop_faults(made) == []
    seconds = drawn.FRAMES * drawn.MS / 1000
    assert all(flashes(made, n.removesuffix("_still")) / seconds <= 3 for n in made if n.endswith("_still"))


def test_planted_faults_in_a_loop_are_caught():
    made = effects.straight_smoke([])
    assert loop_faults(made) == []
    assert loop_faults({n: i for n, i in made.items() if n != "smoke_4"}) == ["smoke: frames missing or of different sizes"]
    assert loop_faults({n: made["smoke_1"] for n in made}) == ["smoke: does not move"]
    white, black = Image.new("RGBA", (4, 4), "white"), Image.new("RGBA", (4, 4), "black")
    blink = {f"b_{i + 1}": white if i % 2 else black for i in range(drawn.FRAMES)}
    assert flashes(blink, "b") / (drawn.FRAMES * drawn.MS / 1000) > 3


def test_a_person_has_every_common_pose_and_what_their_entry_asks(sheet: Image.Image):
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


DARK_LINE = (22, 18, 20, 255)


@pytest.fixture
def dressed() -> Image.Image:
    """Twelve figures as wide as their cell, striped in every family a wear may recolour."""
    img = Image.new("RGBA", (78, 144))
    draw = ImageDraw.Draw(img)
    stripes = ((200, 40, 40), (230, 140, 40), (220, 210, 60), (60, 160, 60), (60, 90, 200), (160, 80, 200),
               (120, 120, 125), (230, 230, 235), (120, 80, 50), (240, 200, 170))
    for cell in range(12):
        for x in range(26):
            left, top, colour = cell % 3 * 26 + x, cell // 3 * 36 + 7, stripes[x % len(stripes)]
            draw.line((left, top, left, top + 26), fill=(*colour, 255))
    return img


def lined_at_the_edge(img: Image.Image) -> int:
    """How many pixels of the dark line's colour lie against clear ground."""
    wide = Image.new("RGBA", (img.width + 2, img.height + 2))
    wide.paste(img, (1, 1))
    clear = kit.point(wide.getchannel("A"), lambda a: 255 if not a else 0).filter(ImageFilter.MaxFilter(3))
    away = ImageChops.difference(wide.convert("RGB"), Image.new("RGB", wide.size, DARK_LINE[:3])).split()
    same = ImageChops.lighter(ImageChops.lighter(away[0], away[1]), away[2])
    return ImageChops.darker(kit.point(same, lambda v: 255 if not v else 0), clear).histogram()[255]


def test_nobody_has_a_dark_line_round_them_in_any_state(dressed: Image.Image, monkeypatch: pytest.MonkeyPatch):
    held = things.Thing(Image.new("RGBA", (3, 9), "red"), (1, 4), "one")

    def thing(name: str) -> things.Thing:
        return held
    monkeypatch.setattr(figures, "thing", thing)   # a thing's own drawing is read from the packs
    table, states_seen = build.people(), 0
    for name, person in table["people"].items():
        made = figures.poses({"_sheet": dressed}, person, table["wear"])
        for state, img in made.items():
            assert not lined_at_the_edge(build.shown_as({"id": name, "kind": "person"}, img)), f"{name} {state}"
            states_seen += 1
    assert states_seen > 1000, "the people were not drawn"
    boxed = dressed.crop((0, 0, figures.SIDE, figures.SIDE))
    assert not lined_at_the_edge(build.shown_as({"id": build.LENS, "kind": "prop"}, boxed)), "the lens is on a person"
    boxed.paste(DARK_LINE, (0, 0, 40, 1))
    assert lined_at_the_edge(boxed), "the probe can see one"


def test_the_shadow_under_a_sitter_is_the_soft_one(sheet: Image.Image):
    img = figures.sitting(figures.Figure(sheet), "front")
    assert img.getpixel((figures.FEET[0] - 7, figures.FEET[1] - 2)) == kit.resize(props.figure_shadow(20), (20, 4), Image.Resampling.BOX).getpixel((3, 2))
