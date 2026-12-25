"""What the player's hand draws again and again: a road, a ring of stakes, a roof, a tree. Any sheet may use them."""
from __future__ import annotations

import math

from charts.hand import Colour, Hand, Path, Spot, beside, curve, ring, walk

EMBER: Colour = (206, 104, 34)
FLAME: Colour = (255, 226, 158)


def road(h: Hand, path: Path, apart: float = 14, wide: float = 4.6) -> None:
    """Two lines close together."""
    middle = curve(path)
    for side in (-apart / 2, apart / 2):
        h.stroke(beside(middle, side), wide, .86, lifts=.7, taper=.7)


def ruled(h: Hand, path: Path) -> None:
    """One faint line, perfectly straight: somebody laid an edge to it."""
    h.stroke(path, 3.4, .56, wobble=0, taper=1)


def dashed(h: Hand, path: Path, dash: float = 13, gap: float = 9, wide: float = 4.6) -> None:
    steps, at = curve(path), 0
    while at < len(steps) - 4:
        end = at + round(dash * h.rng.uniform(.8, 1.2))
        h.stroke(steps[at:end + 1], wide, .85, taper=.7)
        at = end + round(gap * h.rng.uniform(.85, 1.15))


def stake(h: Hand, x: float, y: float, high: float = 17, wide: float = 4.4) -> None:
    """Its foot is at the point."""
    lean = h.rng.uniform(-1.8, 1.8)
    h.stroke([(x, y - wide / 2), (x + lean, y - high)], wide, .92, taper=.75)


def rag(h: Hand, x: float, y: float, way: int = -1) -> None:
    """From the top of a stake, blown to one side."""
    drop = h.rng.uniform(2, 5)
    h.fill([(x, y), (x + way * 13, y + drop), (x + way * 10, y + drop + 6), (x, y + 8)], .78)
    h.stroke([(x, y + 1), (x + way * 13, y + drop + 2)], 3, .85)


def stakes_round(h: Hand, x: float, y: float, wide: float, high: float, many: int, tall: float, open_top: float = 0) -> None:
    """A ring of stakes, those at the back first. `open_top`: how much of a turn is left open at the top."""
    turns = [open_top / 2 + (1 - open_top) * (n + (0 if open_top else .5)) / (many - (1 if open_top else 0)) for n in range(many)]
    spots = [(x + wide * math.sin(math.tau * t), y - high * math.cos(math.tau * t)) for t in turns]
    for sx, sy in sorted(spots, key=lambda s: s[1]):
        stake(h, sx + h.rng.uniform(-1, 1), sy, tall * h.rng.uniform(.85, 1.12), 3.8)


def roof(h: Hand, x: float, y: float, wide: float, high: float) -> None:
    """A gable with its walls under it. The point is the middle of its foot."""
    eave, half = y - high * .42, wide / 2
    h.fill([(x - half, eave), (x, y - high), (x + half, eave)], .3)
    h.stroke([(x - half - 2, eave + 1), (x, y - high)], 3.8, 1)
    h.stroke([(x, y - high), (x + half + 2, eave + 1)], 3.8, 1)
    for side in (-1, 1):
        h.stroke([(x + side * (half - 2), eave), (x + side * (half - 2), y - 2)], 3.2, .95)
    h.stroke([(x - half + 2, y - 2), (x + half - 2, y - 2)], 3, .7)


def steam(h: Hand, x: float, y: float, high: float, wide: float = 3.4, press: float = .74, sway: float = 4) -> None:
    """A thread going up from the point."""
    turn = h.rng.uniform(0, 1)
    path = [(x + sway * math.sin(math.tau * (turn + n / 14)) * (.4 + n / 20), y - high * n / 20) for n in range(21)]
    h.stroke(path, wide, press, wobble=.6, taper=.35)


def warm_ring(h: Hand, x: float, y: float, size: float, high: float) -> None:
    """A ring with three short lines over it for the steam."""
    h.stroke(ring(x, y, size, size * .8, h.rng.random()), 4.8, .92)
    for off in (-.62, 0, .62):
        steam(h, x + off * size, y - size * .8 - 6, high * (1.15 if off == 0 else 1), 3.8, .85, 2.4)


def cross(h: Hand, x: float, y: float, half: float = 11) -> None:
    for side in (-1, 1):
        h.stroke([(x - side * half, y - half), (x + side * half, y + half)], 5.4, .95)


def trunk(h: Hand, x: float, y: float, high: float, wide: float, press: float) -> None:
    """A bare one: upright, and a twig or two."""
    lean = h.rng.uniform(-3, 3)
    h.stroke([(x, y - wide / 2), (x + lean * .4, y - high * .5), (x + lean, y - high)], wide, press, taper=.5)
    for _ in range(h.rng.choice((1, 2, 2))):
        at, side = h.rng.uniform(.5, .82), h.rng.choice((-1, 1))
        foot: Spot = (x + lean * at, y - high * at)
        h.stroke([foot, (foot[0] + side * high * .2, foot[1] - high * .2)], wide * .62, press * .92, taper=.4)


def hill(h: Hand, path: Path, shade: int = 5) -> list[Spot]:
    """Its outline from the left foot to the right, and short strokes down the side away from the light."""
    line = curve(path)
    h.stroke(line, 5.4, .92, lifts=.3)
    for n in range(shade):
        x, y = line[round(len(line) * (.62 + .3 * n / shade))]
        h.stroke([(x - 5, y + 8), (x - 9 + n, y + 8 + h.rng.uniform(9, 15))], 3, .55)
    return line


def rays(h: Hand, x: float, y: float, start: float, long: float, turns: Path, colour: Colour = EMBER) -> None:
    for dx, dy in turns:
        far = math.hypot(dx, dy)
        h.stroke([(x + dx / far * start, y + dy / far * start), (x + dx / far * (start + long), y + dy / far * (start + long))], 3.8, .95, colour=colour)


def lying(h: Hand, x: float, y: float) -> None:
    """A few stakes lying flat."""
    for dx, dy, lean in ((-9, 7, .12), (5, 1, -.3), (-3, -6, .42), (9, 9, -.06)):
        half = h.rng.uniform(13, 17)
        h.stroke([(x + dx - half * math.cos(lean), y + dy - half * math.sin(lean)), (x + dx + half * math.cos(lean), y + dy + half * math.sin(lean))], 4.4, .9, taper=.75)


def along(path: Path, every: float) -> list[Spot]:
    steps = walk(path)
    many = max(1, round(len(steps) / every))
    return [steps[min(len(steps) - 1, round(n * (len(steps) - 1) / many))] for n in range(many + 1)]
