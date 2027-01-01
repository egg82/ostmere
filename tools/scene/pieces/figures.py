"""A person's poses, all from their one walking sheet, so that they look the same in every one of them.

A person's recipe gives `_sheet` (twelve cells) and may give, as pictures the size of a cell, `_over_front`, `_over_left`,
`_over_right`, `_over_back` (always on them), `_behind_...` (the same, behind them), `_load_...` (what they go about with and put
down to do anything but walk) and `_under_...` (the same, behind them); a right-hand one left out is the left one turned round. people.toml says what else each person is seen wearing and doing.
Every picture here is drawn on one square with the feet at FEET, and is written out with them still in its middle."""
from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import TypedDict

from PIL import Image, ImageFilter

from draw import kit
from pieces.people.beds import asleep, covered, lying, on_side, propped
from pieces.people.body import FEET, SIDE, Figure, moved, only_rows, shadow, square
from pieces.dress import FACINGS
from pieces.ops import flip, light
from pieces.recipe import MARK, State, States, is_marked, stack, states
from pieces.things import Thing, burns, thing

LINE = (22, 18, 20, 255)
HANDS = {"one": ((6, 10), (-4, 10)), "both": ((0, 12), (-7, 12))}
"""Where the hand that holds a thing is, from the feet: across and up, seen from the front and from the left."""


class Person(TypedDict, total=False):
    """One person's entry in people.toml."""
    cover: str
    coat: str
    scarf: str
    does: list[str]
    wears: list[str]


def held(img: Image.Image, thing: Thing, facing: str, dy: int = 0, dx: int = 0, rests: bool = False) -> Image.Image:
    """The figure with a thing in the hand: before them at the front and the sides, hidden behind them at the back."""
    side = facing in ("left", "right")
    thing = thing.seen_from(facing)
    x, up = HANDS[thing.hand][side]
    art, y = square(), FEET[1] - up + dy - thing.grip[1]
    if rests:   # on the ground, not cut off by it
        y = min(y, FEET[1] - 1 - (thing.art.getbbox() or (0, 0, 0, 0))[3])
    art.alpha_composite(thing.art, (FEET[0] + x + dx - thing.grip[0], y))
    art = only_rows(moved(flip(art), -1, 0) if facing == "right" else art, FEET[1], 1)
    under, over = (art, img) if facing == "back" else (img, art)
    out = under.copy()
    out.alpha_composite(over)
    return out


def _leaning(img: Image.Image, n: int, hip: int) -> Image.Image:
    """The rows above the hip slid sideways, the top one n pixels, and let down as far as half that."""
    out, top = only_rows(img, hip, 0), square()
    for up in range(hip, 40):
        y = FEET[1] - up - 1
        top.paste(img.crop((0, y, SIDE, y + 1)), (round(n * (up - hip + 3) / (36 - hip)), y))
    base = square()
    base.alpha_composite(out)
    base.alpha_composite(moved(top, 0, abs(n) // 3))
    return base


def standing(who: Figure, facing: str) -> Image.Image:
    return who.frame(facing)


def sitting(who: Figure, facing: str) -> Image.Image:
    """The body let down over its own feet, which are put out in front of it."""
    img, out = who.frame(facing), square()
    drop, boots = (5, 6) if who.child else (8, 8)
    shadow(out, 14 if who.child else 20)
    body = moved(only_rows(img, 40, boots + 1), 0, drop)
    feet = only_rows(img, boots, 3)
    ahead = {"front": (0, 1), "back": (0, 0), "left": (-4, 0), "right": (4, 0)}[facing]
    if facing != "back":
        out.alpha_composite(moved(feet, ahead[0], ahead[1]))
    out.alpha_composite(body)
    if facing == "front":
        out.alpha_composite(moved(only_rows(img, boots - 2, 3), 0, 2))
    return out


def crouching(who: Figure, facing: str) -> Image.Image:
    img, out, drop = who.frame(facing), square(), 4 if who.child else 6
    shadow(out, 14 if who.child else 20)
    out.alpha_composite(moved(only_rows(img, 40, drop + 3), 0, drop))
    return _leaning(out, {"left": -4, "right": 4}.get(facing, 0), 9)


def bending(who: Figure, facing: str) -> Image.Image:
    return _leaning(who.frame(facing), {"left": -7, "right": 7}.get(facing, 0), 11)


BODY: dict[str, Callable[[Figure, str], Image.Image]] = {
    "standing": standing, "sitting": sitting, "crouching": crouching, "bending": bending}
LOW = {"standing": 0, "sitting": 7, "crouching": 6, "bending": 3}
AHEAD = {"standing": 0, "sitting": 0, "crouching": -3, "bending": -2}


def _bowed(who: Figure, img: Image.Image, facing: str, down: int) -> Image.Image:
    """A sitting figure with the head let down that far, and forward or to one side by a pixel."""
    neck = 11 if who.child else 8
    head, out = only_rows(img, 40, neck), only_rows(img, neck, 0)
    out.alpha_composite(moved(head, -1 if facing == "left" else 1, down))
    return out


def dozing(who: Figure, facing: str) -> Image.Image:
    """Asleep sitting up: the eyes shut and the head let fall."""
    img = sitting(who, facing)
    return _bowed(who, img if who.child else _shut(img, facing), facing, 2)


def _shut(img: Image.Image, facing: str) -> Image.Image:
    """The upper row of each eye painted as the skin beside it, in a sitting figure."""
    out, y, px = img.copy(), FEET[1] - 12, img.load()
    assert px is not None
    if facing == "back":
        return out
    for x in range(FEET[0] - 6, FEET[0] + 7):
        here, under = kit.rgba(px, x, y), kit.rgba(px, x, y + 1)
        if here[3] and light(here) < 0.3 and light(under) < 0.3:
            skin = [p for p in (kit.rgba(px, x + i, y) for i in (1, -1, 2, -2)) if light(p) > 0.7]
            out.paste(skin[0] if skin else here, (x, y, x + 1, y + 1))
    return out


def doing(who: Figure, how: str, what: str) -> States:
    """The body in one way of holding itself, with a thing in hand, for the facings it can be seen from. "walking" is the
    walk's twelve frames, the thing held instead of what is otherwise carried."""
    if how == "walking":
        return {f"{what}_{f}_{i + 1}": held(who.frame(f, i), thing(what, who.marked), f, 0 if i == 1 else 1)
                for f in FACINGS for i in range(3)}
    seen = ("front", "left", "right", "back") if how in ("standing", "sitting") else ("left", "right")
    held_thing, body = thing(what, who.marked), {f: BODY[how](who, f) for f in seen}
    if how == "sitting" and held_thing.seated:   # worked at on the knees, the head over it
        held_thing, body = thing(held_thing.seated, who.marked), {f: _bowed(who, i, f, 1) for f, i in body.items()}
    return {f"{how}_{what}_{f}": held(body[f], held_thing, f, LOW[how], AHEAD[how] if f in ("left", "right") else 0, how == "sitting")
            for f in seen}


def walking(who: Figure) -> States:
    return {f"{f}_{i + 1}": who.frame(f, i, True) for f in FACINGS for i in range(3)}


def common(who: Figure, cover: str) -> States:
    """What everybody has: the walk, standing with the load put down, sitting, bending to work, and the beds."""
    return walking(who) | {f"{how}_{f}": BODY[how](who, f) for how in ("standing", "sitting") for f in FACINGS} | {
        f"{how}_{f}": BODY[how](who, f) for how in ("crouching", "bending") for f in ("left", "right")} | {
        "lying": lying(who), "asleep": asleep(who, cover), "asleep_bare": asleep(who, cover, False), "covered": covered(who, cover), "propped": propped(who, cover),
        "asleep_side": on_side(who, cover)} | {f"asleep_sitting_{f}": dozing(who, f) for f in FACINGS}


def worn(who: Figure, chain: str, wears: Mapping[str, Mapping[str, State]], own: Mapping[str, str]) -> Figure:
    """The same person with some wears put on, one over the other."""
    sheet, on, foot_out = who.sheet, dict(who.worn), False
    for name in chain.split("+"):
        recipe = dict(wears[name])
        ops, foot_out = recipe.pop("sheet", None), bool(recipe.pop("foot_out", foot_out))
        if isinstance(ops, str):
            sheet = states({"_": f"1 | {ops.format(**own)}"}, [sheet], {})["_"]
        for where, img in states(recipe, [], {}).items():
            before = on.get(f"_{where}")
            on[f"_{where}"] = stack([(before, 0, 0), (img, 0, 0)]) if before is not None else img
    return Figure(sheet, on, foot_out, who.marked)


def marks(made: States, person: Person, wears: Mapping[str, Mapping[str, State]]) -> States:
    """The marks of the poses with something in them that burns: every pose again, with the marks for what is worn and held."""
    worn_marks = {name.removeprefix(MARK): img for name, img in made.items() if name.startswith(MARK)}
    if not worn_marks and not any(burns(does.split()[1]) for does in person.get("does", [])):
        return {}
    return {f"{MARK}{name}": img for name, img in poses(made | worn_marks, person, wears, True).items()
            if any(isinstance(p, tuple) and is_marked((p[0], p[1], p[2], p[3])) for _, p in img.getcolors(SIDE * SIDE) or ())}


def poses(made: States, person: Person, wears: Mapping[str, Mapping[str, State]], marked: bool = False) -> States:
    """Every picture of one person, by name: "<pose>", "<how>_<thing>_<facing>", and "<wear>_<pose>" for what they wear."""
    who, cover = Figure(made["_sheet"], made, marked=marked), person.get("cover", "linen")
    own = {"coat": person.get("coat", "bear"), "scarf": person.get("scarf", "hide")}
    out = common(who, cover)
    for how, what in (d.split() for d in person.get("does", [])):
        out |= doing(who, how, what)
    for chain in person.get("wears", []):
        dressed, name = worn(who, chain, wears, own), chain.replace("+", "_")
        some = common(dressed, cover)
        out |= {f"{name}_{pose}": img for pose, img in some.items() if not pose.startswith(("crouching", "covered"))}
    return out


def finish(img: Image.Image, lined: bool = True) -> Image.Image:
    """At the scene's scale, the feet in the middle, and `lined` with the dark line that today's people have round them."""
    box = img.getchannel("A").getbbox()
    if box is None:
        return kit.up(img)
    half = max(FEET[0] - box[0], box[2] - FEET[0]) + 1
    big = kit.up(img.crop((FEET[0] - half, box[1] - 1, FEET[0] + half, box[3] + 1)))
    if not lined:
        return big
    return lined_round(big)


def lined_round(big: Image.Image) -> Image.Image:
    """`big` with the dark line round what is in it."""
    out = Image.new("RGBA", big.size, LINE)
    out.putalpha(big.getchannel("A").filter(ImageFilter.MaxFilter(3)))
    out.alpha_composite(big)
    return out
