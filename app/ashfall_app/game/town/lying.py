"""Where people lie (design's 1169): a lying figure needs its own width and not a seat's, and nobody lies hidden."""
from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
from dataclasses import replace

from ...design.conditions import Facts
from ...design.records import Screen
from ..drawn import FigureView, Layer
from .figures import SLEEPS, corners
from .pieces import spot_of

type Box = tuple[int, int, int, int]
LYING = SLEEPS - {"asleep_sitting"} | {"asleep_bare", "covered", "lying", "bound_arm_lying", "bound_foot_lying", "bound_hand_lying",
                                       "propped", "bound_arm_propped", "bound_foot_propped"}
"""The pose table's drawings that are as wide as a bed. `first_lying`, the opening's own, is no wider than somebody sitting."""
BED, PILLOW = (-31, -39, 33, 0), (-31, -37, -4, -4)
"""Of somebody lying, from their foot: the whole of them, and their face. Every one lies with the head to the left."""
BODY, FACE = (-16, -56, 16, -2), (-12, -56, 12, -28)
"""The same of somebody who stands or sits."""
BEHIND, IN_FRONT = (-40, -48, 40, 0), (-60, -80, 60, 0)
"""What a thing takes round its foot where its spot doesn't say what ground it covers. One in front would hide them, so it takes more."""
FAR = 132, 80
"""How far somebody may be moved: two beds each way."""
NEAR = sorted(((x, y) for x in range(-FAR[0], FAR[0] + 1, 6) for y in range(-FAR[1], FAR[1] + 1, 8)), key=lambda by: (abs(by[0]) + 3 * abs(by[1]), by[1] < 0, by[0] < 0))
"""Every step that far, the nearest first. Beside comes before behind or in front."""

EDGE = 16
"""How deep the wall along the bottom of a room is."""


def _at(box: Box, x: int, y: int) -> Box:
    return box[0] + x, box[1] + y, box[2] + x, box[3] + y


def _meet(a: Box, b: Box) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _whole(f: FigureView) -> Box:
    return _at(BED if f.pose in LYING else BODY, f.x, f.y)


def _clear(one: FigureView, taken: Iterable[Box]) -> bool:
    return not any(_meet(_whole(one), box) for box in taken)


def faces_clear(one: FigureView, others: Iterable[FigureView]) -> bool:
    """No face of theirs or of his is under the other, who is drawn later if their foot is lower, or as low and further right."""
    for o in others:
        under, over = sorted((one, o), key=lambda f: (f.y, f.x))
        if _meet(_at(PILLOW if under.pose in LYING else FACE, under.x, under.y), _whole(over)):
            return False
    return True


def grounds(things: Mapping[str, Screen], spots: Sequence[Screen], picture: str, layers: Mapping[str, tuple[Layer, ...]], facts: Facts,
            work: str | None) -> list[Box]:
    """The ground under everything that stands in the picture."""
    here = {s.id: s for s in spots if s.fields["picture"] == picture and s.fields.get("box")}
    standing = {spot_of(thing, facts, work) for name, thing in things.items() if layers.get(name, (Layer.STANDING,))[0] is Layer.STANDING}
    return [corners(spot.fields["box"]) for name, spot in here.items() if name in standing]


def solid(foot: tuple[int, int], size: tuple[int, int]) -> Box:
    """What a thing takes whose size is known."""
    return foot[0] - size[0] // 2, foot[1] - size[1], foot[0] + size[0] // 2, foot[1]


def _on(f: FigureView, solids: Iterable[Box]) -> bool:
    """A fifth or more of them is where a solid thing is: under it, or over it."""
    left, top, right, bottom = _whole(f)
    most = (right - left) * (bottom - top)
    return any(5 * max(0, min(right, r) - max(left, l)) * max(0, min(bottom, b) - max(top, t)) >= most for l, t, r, b in solids)


def before(f: FigureView, walls: Iterable[Box]) -> FigureView:
    """In front of whatever stands over their face."""
    face = _at(PILLOW, f.x, f.y)
    return replace(f, y=max([f.y, *(wall[3] + 1 for wall in walls if f.y < wall[3] < f.y + FAR[1] and _meet(face, wall))]))


def _in_way(f: FigureView, thing: tuple[int, int]) -> bool:
    return _meet(_whole(f), _at(IN_FRONT if thing[1] > f.y else BEHIND, *thing))


def _free(f: FigureView, size: tuple[int, int], walls: Sequence[Box], things: Sequence[tuple[int, int]],
          solids: Sequence[Box]) -> Iterator[FigureView]:
    for dx, dy in NEAR:
        to = replace(f, x=f.x + dx, y=f.y + dy)
        left, top, right, bottom = bed = _whole(to)
        if left >= 0 and top >= 0 and right <= size[0] and bottom <= size[1] - EDGE and not _on(to, solids) \
                and not any(_meet(bed, wall) for wall in walls) and not any(_in_way(to, thing) for thing in things):
            yield to


def _by_the_blanket(f: FigureView, size: tuple[int, int], walls: Sequence[Box], high: Sequence[Box], things: Sequence[tuple[int, int]],
                    solids: Sequence[Box], there: Sequence[FigureView]) -> FigureView:
    """The nearest place where no face is covered: what they are in or beside by their own record bars nothing, and then no thing does.
    One off every solid thing comes first."""
    past = [wall for wall in high if not _meet(_whole(f), wall)], [thing for thing in things if not _in_way(f, thing)]
    places = (f, *_free(f, size, *past, solids), *_free(f, size, (), (), ()))
    return min((p for p in places if before(p, walls) == p and faces_clear(p, there)), key=lambda p: _on(p, solids), default=f)


def laid(figures: Sequence[FigureView], beds: Collection[tuple[int, int]], walls: Sequence[Box], things: Sequence[tuple[int, int]],
         solids: Sequence[Box], size: tuple[int, int]) -> tuple[FigureView, ...]:
    """Everybody in the same order, and whoever lies where somebody, a bed or a solid thing already is at the nearest free place. With
    none, two may overlap by the blanket and never over a face. Whoever stands or sits, and whoever lies on a bed of `beds`, stays.
    `things` is where the things of no known size stand, and `solids` what the others take."""
    still = [f for f in figures if f.pose not in LYING or (f.x, f.y) in beds]
    stays = {f.person for f in still}
    there, taken = [*still], [*(_whole(f) for f in still), *(_at(BED, x, y) for x, y in beds)]
    waiting: list[FigureView] = []
    for f in (before(f, walls) for f in figures if f.person not in stays):
        if _clear(f, taken) and not _on(f, solids):
            there.append(f)
            taken.append(_whole(f))
        else:
            waiting.append(f)
    # A drawing is up to twice as high as the ground it stands on.
    grounded = {((left + right) // 2, bottom) for left, _, right, bottom in walls}
    things = [thing for thing in things if thing not in grounded]
    high = [(left, 2 * top - bottom, right, bottom) for left, top, right, bottom in walls]
    for f in waiting:
        got = next((p for p in _free(f, size, high, things, solids) if _clear(p, taken)), None) \
            or _by_the_blanket(f, size, walls, high, things, solids, there)
        there.append(got)
        taken.append(_whole(got))
    now = {f.person: f for f in there}
    return tuple(now[f.person] for f in figures)
