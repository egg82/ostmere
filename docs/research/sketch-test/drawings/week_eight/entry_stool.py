"""Journal entry `stool`. Run: bash render.sh entry_stool -> entry_stool_ink.png

Ratios, seat height H = 300 above the floor: seat ~1.0 H across and ~0.1 H thick; legs splayed ~0.08 H outward, ~0.07 H across;
three legs reach the floor, the fourth stops ~0.08 H short of it. The floor is drawn as a cut edge in three courses,
each ~0.08 H deep, with the stool standing on the top one.
Description and the words on the page: content/team/week-eight/sketches/.
"""
import os
from journal import *

SEED = int(os.environ.get("SEED", 62))
pen = JournalPen(SEED)
L = Layout(int(os.environ.get("LAYOUT_SEED", 8)), "../../../../content/team/week-eight/sketches/stool", text_scale=1.3)
A = lambda *p: np.array(p, float)
rng = np.random.default_rng(SEED)

FLOOR, SEAT = 440, 190
SEATC = A(300, SEAT)
LEGS = {"l": [A(206, SEAT + 30), A(184, FLOOR - 2)], "r": [A(398, SEAT + 30), A(424, FLOOR - 26)],
        "f": [A(300, SEAT + 52), A(302, FLOOR + 14)], "b": [A(344, SEAT + 20), A(356, FLOOR - 18)]}

seat = mk("seat", [ell_poly(SEATC, 140, 42, 0), tube([A(160, SEAT + 6), A(300, SEAT + 30), A(440, SEAT + 6)], [30, 30, 30])], 6, z=5, tone=0.15, lw=1.9,
          hatch_angle=70, hatch_spacing=4.0)
legs = [mk("leg_" + k, [tube(c, [24, 20])], 2, z=(3 if k in "lrb" else 4), tone=0.3 if k == "b" else 0.15, lw=1.7, hatch_angle=80, hatch_spacing=3.6)
        for k, c in LEGS.items()]
parts = [*legs, seat]

with L.figure(pen, (300, 320)):
    with pen.construction():
        pen.line([(70, FLOOR), (540, FLOOR - 4)], w=0.45, wobble=0.6, overshoot=8)
        pen.line([(300, SEAT - 50), (300, FLOOR + 30)], w=0.4, wobble=0.5, overshoot=6)
        hand_ellipse(pen, SEATC, 140, 42, 0)
        for c in LEGS.values():
            bones(pen, c)
    # the floor: three courses seen at the cut edge, boards joined at their ends
    for k, y in enumerate((FLOOR + 16, FLOOR + 62, FLOOR + 106)):
        pen.line([(54, y), (546, y + rng.uniform(-2, 2))], w=1.5 - k * 0.2, wobble=0.5, overshoot=3, passes=2, spread=0.5)
        for j in range(4):
            x = 90 + j * 120 + rng.uniform(-30, 30) + k * 40
            pen.line([(x, y), (x + rng.uniform(-3, 3), y + 44)], w=0.8, wobble=0.3)
        for q in range(6):
            x0 = rng.uniform(60, 430)
            pen.line([(x0, y + rng.uniform(8, 36)), (x0 + rng.uniform(30, 90), y + rng.uniform(8, 36))], w=0.45, wobble=0.5)
    pen.line([(54, FLOOR + 16), (54, FLOOR + 150)], w=1.5, wobble=0.5)
    pen.line([(546, FLOOR + 16), (546, FLOOR + 150)], w=1.5, wobble=0.5)
    pen.line([(54, FLOOR + 150), (546, FLOOR + 150)], w=1.0, wobble=0.6)
    ink_figure(pen, parts, SEED, hatch_t=0.6, part_t={"seat": 0.45})
    for k in range(5):                                                   # the seat's worn top: grain and a ring of use
        y = SEAT - 12 + k * 6
        pen.line([(200 + k * 6, y), (260 + k * 12, y + rng.uniform(-1.5, 1.5))], w=0.5, wobble=0.4)
    pen.ellipse(SEATC + (4, -2), 74, 18, w=0.6, turns=0.8, wobble=0.5)
    for k in LEGS:
        c = LEGS[k]
        pen.line([c[0] + (-7, 14), c[0] + (7, 14)], w=0.7, wobble=0.2)    # where each leg is pegged through the seat
    # the short leg: its foot well clear of the floor, the floor's shadow under the others
    foot = LEGS["r"][1]
    pen.line([foot + (-12, 2), foot + (12, 2)], w=1.3, wobble=0.15)
    pen.line([foot + (-8, 10), foot + (30, 12)], w=0.45, wobble=0.4)
    for k in "lf":
        c = LEGS[k][1]
        for q in range(4):
            pen.line([c + (-16 + q * 3, 6 + q * 2), c + (22 + q * 5, 6 + q * 2)], w=0.5, wobble=0.4)


def s_gap(pen):
    """The short leg's foot, and the floor under it."""
    pen.line([A(50, 20), A(56, 100), A(80, 100), A(84, 20)], w=1.3, wobble=0.25, passes=2, spread=0.5)
    pen.line([A(30, 100), A(110, 100)], w=0.8, wobble=0.15)
    pen.line([A(24, 134), A(120, 134)], w=1.2, wobble=0.4)
    for k in range(4):
        pen.line([A(30 + k * 6, 112 + k * 6), A(100 + k * 3, 112 + k * 6)], w=0.5, wobble=0.4)
    pen.line([A(118, 100), A(118, 134)], w=0.8, wobble=0.2)
    pen.line([A(126, 100), A(126, 134)], w=0.8, wobble=0.2)


def s_top(pen):
    """The seat from above: the four pegs in a square."""
    hand_ellipse(pen, (70, 70), 56, 52, 0, w=1.1, passes=2)
    for dx, dy in ((-24, -22), (24, -22), (-24, 22), (24, 22)):
        pen.ellipse(A(70 + dx, 70 + dy), 5, 5, w=0.9, turns=1.0, wobble=0.15)
    pen.line([(70, 12), (70, 128)], w=0.45, wobble=0.5)
    pen.line([(12, 70), (128, 70)], w=0.45, wobble=0.5)


def first_try(pen):
    pen.line([(30, 50), (110, 50)], w=0.9, wobble=0.5)
    for x in (36, 62, 90, 108):
        pen.line([(x, 50), (x + 2, 120)], w=0.8, wobble=0.4)


L.page(pen, {"gap": (s_gap, (14, 14, 134, 142)), "top": (s_top, (10, 10, 132, 132))},
       crossed_draw=(first_try, (20, 40, 120, 128)))
save(pen, os.environ.get("OUT", "entry_stool"))
