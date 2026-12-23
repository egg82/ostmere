"""A person's poses, all from their one walking sheet, so that they look the same in every one of them.

A person's recipe gives `_sheet` (twelve cells) and may give, as pictures the size of a cell, `_over_front`, `_over_left`,
`_over_right`, `_over_back` (always on them), `_behind_...` (the same, behind them), `_load_...` (what they go about with and put
down to do anything but walk) and `_under_...` (the same, behind them); a right-hand one left out is the left one turned round. people.toml says what else each person is seen wearing and doing.
Every picture here is drawn on one square with the feet at FEET, and is written out with them still in its middle."""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import TypedDict

from PIL import Image, ImageDraw, ImageFilter

from draw import kit
from pieces.dress import FACINGS, cell
from pieces.ops import flip, light, trim
from pieces.palette import INKS, RAMPS
from pieces.recipe import State, States, stack, states
from pieces.things import Thing, thing

SIDE = 72
FEET = (36, 56)
LINE = (22, 18, 20, 255)
HANDS = {"one": ((6, 10), (-4, 10)), "both": ((0, 12), (-7, 12))}
"""Where the hand that holds a thing is, from the feet: across and up, seen from the front and from the left."""


def square() -> Image.Image:
    return Image.new("RGBA", (SIDE, SIDE))


def shadow(img: Image.Image, wide: int) -> None:
    dark = Image.new("RGBA", (wide, 4), (*INKS["outline"], 255))
    dark.paste((0, 0, 0, 0), (0, 0, 2, 1))
    dark.paste((0, 0, 0, 0), (wide - 2, 0, wide, 1))
    dark.paste((0, 0, 0, 0), (0, 3, 2, 4))
    dark.paste((0, 0, 0, 0), (wide - 2, 3, wide, 4))
    img.alpha_composite(dark, (FEET[0] - wide // 2, FEET[1] - 4))


class Person(TypedDict, total=False):
    """One person's entry in people.toml."""
    cover: str
    coat: str
    scarf: str
    does: list[str]
    wears: list[str]


@dataclass(frozen=True)
class Figure:
    sheet: Image.Image
    worn: Mapping[str, Image.Image] = field(default_factory=dict[str, Image.Image])
    foot_out: bool = False

    @property
    def child(self) -> bool:
        return self.sheet.width < 60

    def frame(self, facing: str, step: int = 1, loaded: bool = False) -> Image.Image:
        """One cell with what is carried, on a square, the feet at FEET."""
        w, h = cell(self.sheet)
        y, out, body = FACINGS.index(facing) * h, square(), square()
        body.paste(self.sheet.crop((step * w, y, step * w + w, y + h)), (FEET[0] - w // 2, FEET[1] - h))
        bob = 0 if step == 1 else 1
        for layer in ("under", "behind", "body", "over", "load") if loaded else ("behind", "body", "over"):
            img = body if layer == "body" else self._carried(layer, facing)
            if img is not None:
                out.alpha_composite(img if layer == "body" else _moved(img, 0, bob))
        return out

    def _carried(self, layer: str, facing: str) -> Image.Image | None:
        """What is worn or carried on this side, on a square as the body is."""
        w, h = cell(self.sheet)
        img, turned = self.worn.get(f"_{layer}_{facing}"), False
        if img is None and facing == "right":
            img, turned = self.worn.get(f"_{layer}_left"), True
        if img is None:
            return None
        out = square()
        out.alpha_composite(img, (FEET[0] - w // 2, FEET[1] - h))
        return _moved(flip(out), -1, 0) if turned else out


def held(img: Image.Image, thing: Thing, facing: str, dy: int = 0, dx: int = 0, rests: bool = False) -> Image.Image:
    """The figure with a thing in the hand: before them at the front and the sides, hidden behind them at the back."""
    side = facing in ("left", "right")
    x, up = HANDS[thing.hand][side]
    art, y = square(), FEET[1] - up + dy - thing.grip[1]
    if rests:   # on the ground, not cut off by it
        y = min(y, FEET[1] - 1 - (thing.art.getbbox() or (0, 0, 0, 0))[3])
    art.alpha_composite(thing.art, (FEET[0] + x + dx - thing.grip[0], y))
    art = _rows(_moved(flip(art), -1, 0) if facing == "right" else art, FEET[1], 1)
    under, over = (art, img) if facing == "back" else (img, art)
    out = under.copy()
    out.alpha_composite(over)
    return out


def _rows(img: Image.Image, top: int, bottom: int) -> Image.Image:
    """Only these rows, counted up from the feet: from `top` above them down to `bottom`."""
    out = square()
    box = (0, FEET[1] - top, SIDE, FEET[1] - bottom)
    out.paste(img.crop(box), box[:2])
    return out


def _moved(img: Image.Image, dx: int, dy: int) -> Image.Image:
    out = square()
    out.paste(img, (dx, dy))
    return out


def _leaning(img: Image.Image, n: int, hip: int) -> Image.Image:
    """The rows above the hip slid sideways, the top one n pixels, and let down as far as half that."""
    out, top = _rows(img, hip, 0), square()
    for up in range(hip, 40):
        y = FEET[1] - up - 1
        top.paste(img.crop((0, y, SIDE, y + 1)), (round(n * (up - hip + 3) / (36 - hip)), y))
    base = square()
    base.alpha_composite(out)
    base.alpha_composite(_moved(top, 0, abs(n) // 3))
    return base


def standing(who: Figure, facing: str) -> Image.Image:
    return who.frame(facing)


def sitting(who: Figure, facing: str) -> Image.Image:
    """The body let down over its own feet, which are put out in front of it."""
    img, out = who.frame(facing), square()
    drop, boots = (5, 6) if who.child else (8, 8)
    shadow(out, 14 if who.child else 20)
    body = _moved(_rows(img, 40, boots + 1), 0, drop)
    feet = _rows(img, boots, 3)
    ahead = {"front": (0, 1), "back": (0, 0), "left": (-4, 0), "right": (4, 0)}[facing]
    if facing != "back":
        out.alpha_composite(_moved(feet, ahead[0], ahead[1]))
    out.alpha_composite(body)
    if facing == "front":
        out.alpha_composite(_moved(_rows(img, boots - 2, 3), 0, 2))
    return out


def crouching(who: Figure, facing: str) -> Image.Image:
    img, out, drop = who.frame(facing), square(), 4 if who.child else 6
    shadow(out, 14 if who.child else 20)
    out.alpha_composite(_moved(_rows(img, 40, drop + 3), 0, drop))
    return _leaning(out, {"left": -4, "right": 4}.get(facing, 0), 9)


def bending(who: Figure, facing: str) -> Image.Image:
    return _leaning(who.frame(facing), {"left": -7, "right": 7}.get(facing, 0), 11)


ROLL = tuple((*shade, 255) for shade in RAMPS["hide"])


def _roll(long: int, deep: int, shades: Sequence[tuple[int, ...]], fold: int = 0) -> Image.Image:
    """A length of cloth lying flat: lit along its far edge, dark along the near one, with folds across it."""
    img = Image.new("RGBA", (long, deep), shades[2])
    img.paste(shades[3], (1, 1, long - 1, 3))
    img.paste(shades[1], (1, deep - 3, long - 1, deep - 1))
    for x in range(fold, long - 2, fold or long):
        img.paste(shades[1], (x, 3, x + 1, deep - 3))
    img.paste(shades[0], (0, 0, long, 1))
    img.paste(shades[0], (0, deep - 1, long, deep))
    img.paste(shades[0], (0, 0, 1, deep))
    img.paste(shades[0], (long - 1, 0, long, deep))
    for corner in ((0, 0), (long - 1, 0), (0, deep - 1), (long - 1, deep - 1)):
        img.putpixel(corner, (0, 0, 0, 0))
    return img


def _flat(who: Figure, facing: str, shut: bool) -> Image.Image:
    """The figure on its back (or its front) along the ground, the head to the left, without the shadow it stood on."""
    img = _rows(who.frame(facing), 40, 4)
    if shut and not who.child:
        lid = img.crop((FEET[0], FEET[1] - 19, FEET[0] + 1, FEET[1] - 18))
        for x in (FEET[0] - 2, FEET[0] + 2):
            img.paste(lid, (x, FEET[1] - 19))
    return trim(img.transpose(Image.Transpose.ROTATE_90))


def lying(who: Figure, facing: str = "front", shut: bool = False) -> Image.Image:
    body, out = _flat(who, facing, shut), square()
    shadow(out, body.width)
    out.alpha_composite(body, (FEET[0] - body.width // 2, FEET[1] - body.height))
    return out


def _foot(img: Image.Image, x: int, up: int) -> None:
    """A bandaged foot, left out on top of the blanket."""
    img.paste((*INKS["outline"], 255), (x, FEET[1] - up, x + 8, FEET[1] - up + 6))
    img.paste((*INKS["linen3"], 255), (x + 1, FEET[1] - up + 1, x + 7, FEET[1] - up + 5))
    img.paste((*INKS["linen1"], 255), (x + 3, FEET[1] - up + 1, x + 4, FEET[1] - up + 5))


def _bed(who: Figure, shut: bool, cover: str, up_to: int) -> Image.Image:
    body, out = _flat(who, "front", shut), square()
    long, deep = body.width + 5, max(body.height, 14) + 1
    x, y = FEET[0] - long // 2, FEET[1] - deep
    out.alpha_composite(_roll(long, deep, ROLL), (x, y))
    out.alpha_composite(body, (x + 2, y + (deep - body.height) // 2))
    blanket = _roll(long - up_to + 1, deep + 1, [(*s, 255) for s in RAMPS[cover]], 7)
    out.alpha_composite(blanket, (x + up_to, y - 1))
    if who.foot_out:
        _foot(out, x + long - 7, 9)
    return out


def asleep(who: Figure, cover: str) -> Image.Image:
    return _bed(who, True, cover, 12 if who.child else 15)


def on_side(who: Figure, cover: str) -> Image.Image:
    """Asleep on one side: the head seen in profile, the knees drawn up under the blanket."""
    body, out = _flat(who, "left", True), square()
    long, deep = body.width + 5, 17
    x, y, up_to = FEET[0] - long // 2, FEET[1] - deep, 11 if who.child else 14
    out.alpha_composite(_roll(long, deep, ROLL), (x, y))
    out.alpha_composite(body, (x + 2, y + 2))
    blanket = [(*s, 255) for s in RAMPS[cover]]
    out.alpha_composite(_roll(long - up_to + 1, deep - 4, blanket, 7), (x + up_to, y + 4))
    hip = ImageDraw.Draw(out)
    hip.chord((x + up_to + 1, y + 2, x + up_to + 13, y + 10), 180, 360, fill=blanket[2], outline=blanket[0])
    return out


def covered(who: Figure, cover: str) -> Image.Image:
    """The blanket right up over the head: only the top of the hair shows."""
    return _bed(who, True, cover, 6)


def propped(who: Figure, cover: str) -> Image.Image:
    """Sitting up in a bed, the back against something and the blanket over the legs."""
    out, up = square(), 13 if who.child else 11
    img = _rows(who.frame("right"), 40, up)
    out.alpha_composite(_roll(34, 10, ROLL), (FEET[0] - 17, FEET[1] - 10))
    out.alpha_composite(_moved(img, -9, up - 5))
    out.alpha_composite(_roll(24, 10, [(*s, 255) for s in RAMPS[cover]], 6), (FEET[0] - 7, FEET[1] - 11))
    if who.foot_out:
        _foot(out, FEET[0] + 10, 12)
    return out


BODY: dict[str, Callable[[Figure, str], Image.Image]] = {
    "standing": standing, "sitting": sitting, "crouching": crouching, "bending": bending}
LOW = {"standing": 0, "sitting": 7, "crouching": 6, "bending": 3}
AHEAD = {"standing": 0, "sitting": 0, "crouching": -3, "bending": -2}


def _bowed(who: Figure, img: Image.Image, facing: str, down: int) -> Image.Image:
    """A sitting figure with the head let down that far, and forward or to one side by a pixel."""
    neck = 11 if who.child else 8
    head, out = _rows(img, 40, neck), _rows(img, neck, 0)
    out.alpha_composite(_moved(head, -1 if facing == "left" else 1, down))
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
        return {f"{what}_{f}_{i + 1}": held(who.frame(f, i), thing(what), f, 0 if i == 1 else 1)
                for f in FACINGS for i in range(3)}
    seen = ("front", "left", "right", "back") if how in ("standing", "sitting") else ("left", "right")
    held_thing, body = thing(what), {f: BODY[how](who, f) for f in seen}
    if how == "sitting" and held_thing.seated:   # worked at on the knees, the head over it
        held_thing, body = thing(held_thing.seated), {f: _bowed(who, i, f, 1) for f, i in body.items()}
    return {f"{how}_{what}_{f}": held(body[f], held_thing, f, LOW[how], AHEAD[how] if f in ("left", "right") else 0, how == "sitting")
            for f in seen}


def walking(who: Figure) -> States:
    return {f"{f}_{i + 1}": who.frame(f, i, True) for f in FACINGS for i in range(3)}


def common(who: Figure, cover: str) -> States:
    """What everybody has: the walk, standing with the load put down, sitting, bending to work, and the beds."""
    return walking(who) | {f"{how}_{f}": BODY[how](who, f) for how in ("standing", "sitting") for f in FACINGS} | {
        f"{how}_{f}": BODY[how](who, f) for how in ("crouching", "bending") for f in ("left", "right")} | {
        "lying": lying(who), "asleep": asleep(who, cover), "covered": covered(who, cover), "propped": propped(who, cover),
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
    return Figure(sheet, on, foot_out)


def poses(made: States, person: Person, wears: Mapping[str, Mapping[str, State]]) -> States:
    """Every picture of one person, by name: "<pose>", "<how>_<thing>_<facing>", and "<wear>_<pose>" for what they wear."""
    who, cover = Figure(made["_sheet"], made), person.get("cover", "linen")
    own = {"coat": person.get("coat", "bear"), "scarf": person.get("scarf", "hide")}
    out = common(who, cover)
    for how, what in (d.split() for d in person.get("does", [])):
        out |= doing(who, how, what)
    for chain in person.get("wears", []):
        dressed, name = worn(who, chain, wears, own), chain.replace("+", "_")
        some = common(dressed, cover)
        out |= {f"{name}_{pose}": img for pose, img in some.items() if not pose.startswith(("crouching", "covered"))}
    return out


def finish(img: Image.Image) -> Image.Image:
    """At the scene's scale with the dark line round it that today's people have, the feet in the middle."""
    box = img.getchannel("A").getbbox()
    if box is None:
        return kit.up(img)
    half = max(FEET[0] - box[0], box[2] - FEET[0]) + 1
    big = kit.up(img.crop((FEET[0] - half, box[1] - 1, FEET[0] + half, box[3] + 1)))
    out = Image.new("RGBA", big.size, LINE)
    out.putalpha(big.getchannel("A").filter(ImageFilter.MaxFilter(3)))
    out.alpha_composite(big)
    return out
