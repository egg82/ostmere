"""The second hide of the sheet `whole_land`, pinned over the top of the first, and what is drawn on it."""
from __future__ import annotations

import functools
import math
import random

from PIL import Image

from charts.hand import INK, Drift, Hand, Path, Spot, curve, ring, walk
from charts.hide import Skin, hide
from charts.inked import dashes, house, ink, inked_road, smoke, stones

COLD = Skin((140, 134, 122), (186, 180, 165), (210, 205, 192))
LAMPS = [(250, 410 - 22 * n) for n in range(12)]


def _lap(rng: random.Random, size: tuple[int, int]) -> list[Spot]:
    """The second hide: over the first one's top and sides, with its foot low on the left, where a leg was."""
    w, _ = size
    sway = [Drift(rng, wave) for wave in (150, 120, 160, 130)]
    top = [(x, 4 + 3 * sway[0](x)) for x in range(5, w - 5, 3)]
    right = [(w - 6 - 4 * sway[1](y), y) for y in range(6, 300, 3)]
    foot = [(x, 306 + 100 / (1 + math.exp((x - 462) / 17)) + 5 * sway[2](x)) for x in range(w - 9, 9, -3)]
    left = [(6 + 4 * sway[3](y), y) for y in range(396, 6, -3)]
    return [*top, *right, *foot, *left]


@functools.cache
def _second(size: tuple[int, int]) -> Image.Image:
    return hide(size, "whole_land/cold", COLD, _lap)


def _on_second(h: Hand) -> None:
    h.on = _second((960, 832))


def cold_sheet(h: Hand, path: Path) -> None:
    h.lay(_second((960, 832)))


def cold_line(h: Hand, path: Path) -> None:
    ink(h, [(250, 422), (250, 168)], 3.4)


def cold_road(h: Hand, path: Path) -> None:
    """It goes up beside the piles: the page draws each one's lamp inside it."""
    inked_road(h, [(254, 422), (274, 398), (277, 330), (273, 260), (276, 196), (262, 168)], 9)
    for x, y in LAMPS:
        for n in range(5):
            turn = math.pi * (n + .1) / 4.2
            sx, sy = x - 12.5 * math.cos(turn), y + 3 - 11.5 * math.sin(turn)
            h.stroke([(sx - 1.4, sy), (sx + 1.4, sy + .4)], 5.6, 1, colour=INK, taper=1)


def footings(h: Hand, path: Path) -> None:
    """The square, and the first stone of the four."""
    (x, y), = path
    corners = [(x - 24, y - 19), (x + 24, y - 19), (x + 24, y + 19), (x - 24, y + 19)]
    for a, b in zip(corners, [*corners[1:], corners[0]], strict=True):
        dashes(h, [a, b])
    block = [(x - 32, y + 13), (x - 17, y + 13), (x - 17, y + 26), (x - 32, y + 26)]
    h.fill(block, .6, colour=INK)
    ink(h, [*block, block[0]], 3.4)


def lamp_house(h: Hand, path: Path) -> None:
    (x, y), = path
    house(h, x, y + 20, 44, 48)


def hollow_road(h: Hand, path: Path) -> None:
    inked_road(h, [(262, 163), (268, 146), (277, 133)], 8)


def scarps(h: Hand, path: Path) -> None:
    """Three lengths of cliff. Where it is broken isn't where anybody gets over it."""
    for start, end in ((336, 566), (578, 752), (762, 896)):
        crest: list[Spot] = [(start, 66)]
        while crest[-1][0] < end - 26:
            x = crest[-1][0] + h.rng.uniform(11, 25)
            crest += [(x, crest[-1][1] + h.rng.uniform(-3, 3)), (x + 3, h.rng.uniform(33, 54))]
        crest.append((end, 68))
        h.stroke(crest, 4.2, .92, lifts=.3)
        for x, y in walk(crest, 13):
            low = min(101, y + h.rng.uniform(20, 42))
            h.stroke([(x, y + 7), (x + h.rng.uniform(-3, 1), low)], 3, .62)


def herd(h: Hand, path: Path) -> None:
    for n in range(6):
        x, y = 569 + n * 16.4, 119 + 2.5 * math.sin(n * 1.7)
        h.fill(ring(x, y, 6, 3.6), 1)
        h.stroke([(x - 4, y), (x + 4, y)], 6, 1, taper=.8)
        h.stroke([(x - 5, y - 1), (x - 8, y - 5)], 3, .95)
        for leg in (-3, 3):
            h.stroke([(x + leg, y + 2), (x + leg, y + 7)], 2.4, .9)


def _way_over(h: Hand, path: Path) -> None:
    _on_second(h)
    line = curve(path)
    for x, y in line[::12]:
        h.rub(x, y, 11, 9)
    for x, y in line[4:-6:11]:
        h.stroke([(x - .8, y), (x + .8, y)], 5, 1, colour=INK, taper=1)


def cross_gully(h: Hand, path: Path) -> None:
    _way_over(h, path)
    for side in (-1, 1):
        h.stroke(curve([(463 + side * 21, 38), (463 + side * 13, 62), (463 + side * 12, 92)]), 4.2, .92)


def cross_ring(h: Hand, path: Path) -> None:
    _way_over(h, path)
    h.rub(723, 66, 15, 14)
    h.stroke(ring(723, 66, 12, 11, .2), 4.4, .95)


def cross_rocks(h: Hand, path: Path) -> None:
    _way_over(h, path)
    for x, y in ((810, 82), (850, 78), (808, 46)):
        rock = [(x - 9, y + 7), (x - 7, y - 5), (x + 2, y - 9), (x + 9, y - 1), (x + 8, y + 7)]
        h.rub(x, y, 11, 10)
        h.fill(rock, .5)
        h.stroke([*rock, rock[0]], 3.4, .95)


def searched(h: Hand, path: Path) -> None:
    (x, y), = path
    stones(h, x, y + 12)
    h.stroke([(x - 17, y - 13), (x + 17, y + 12)], 4, .95)


def leaning(h: Hand, path: Path) -> None:
    (x, y), = path
    stones(h, x - 4, y + 12, 5)


def wool(h: Hand, path: Path) -> None:
    (x, y), = path
    _on_second(h)
    h.rub(x, y - 10, 34, 27)
    for side, low in ((-15, 9), (15, 7)):
        house(h, x + side, y + low, 23, 22)
        smoke(h, x + side + 2, y + low - 24, 25)


def stop(h: Hand, path: Path) -> None:
    (x, y), = path
    _on_second(h)
    h.rub(x + 4, y - 4, 32, 24)
    stones(h, x - 13, y + 11)
    house(h, x + 9, y + 11, 25, 24)
    smoke(h, x + 12, y - 15, 24)
