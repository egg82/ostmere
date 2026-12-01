"""Journal entry `causeway`. Run: bash render.sh entry_causeway -> entry_causeway_ink.png

Drawn in one-point perspective, horizon at y = 250 and vanishing point x = 322: the roadway is ~0.5 of the page wide at the
foot and ~0.02 at the horizon, its side faces ~0.1 as deep as it is wide, a course of stone ~0.07 of the near width deep;
the far shore is a low rise ~0.35 of the page wide, its towers ~0.04 as tall as it is wide.
Description and the words on the page: content/team/week-eight/sketches/.
"""
import os
from journal import *

SEED = int(os.environ.get("SEED", 63))
pen = JournalPen(SEED)
L = Layout(int(os.environ.get("LAYOUT_SEED", 19)), "../../../../content/team/week-eight/sketches/causeway", text_scale=1.3)
A = lambda *p: np.array(p, float)
rng = np.random.default_rng(SEED)

HOR, VX = 250, 322
NEAR_L, NEAR_R, NEAR_Y = 176, 440, 530


def at(y, x_near):
    """x of a roadway edge at height y, from its near x."""
    return VX + (x_near - VX) * (y - HOR) / (NEAR_Y - HOR)


slurry = Part("slurry", [A(20, HOR), A(580, HOR), A(580, 580), A(20, 580)], z=1, tone=0.1, lw=1.4, n=2, smooth_contour=False)
slurry.hatch_angle, slurry.hatch_spacing = -2, 4.2
top = Part("top", [A(at(HOR + 4, NEAR_L), HOR + 4), A(at(HOR + 4, NEAR_R), HOR + 4), A(NEAR_R, NEAR_Y), A(NEAR_L, NEAR_Y)], z=3, tone=0.12, lw=1.8, n=2,
           smooth_contour=False)
top.hatch_angle, top.hatch_spacing = 8, 5.0
lface = Part("lface", [A(at(HOR + 4, NEAR_L), HOR + 4), A(NEAR_L, NEAR_Y), A(NEAR_L - 54, NEAR_Y + 44), A(at(HOR + 20, NEAR_L - 54), HOR + 20)], z=2, tone=0.45,
             lw=1.6, n=2, smooth_contour=False)
lface.hatch_angle, lface.hatch_spacing = 72, 3.2
rface = Part("rface", [A(at(HOR + 4, NEAR_R), HOR + 4), A(NEAR_R, NEAR_Y), A(NEAR_R + 54, NEAR_Y + 44), A(at(HOR + 20, NEAR_R + 54), HOR + 20)], z=2,
             tone=0.3, lw=1.6, n=2, smooth_contour=False)
rface.hatch_angle, rface.hatch_spacing = 72, 3.6
rise = mk("rise", [ell_poly(A(VX + 4, HOR + 6), 128, 20, 0), ell_poly(A(VX + 20, HOR - 4), 62, 16, -4), ell_poly(A(VX - 40, HOR - 2), 52, 12, 4)], 10, z=2, tone=0.35, lw=1.5, hatch_angle=-30, hatch_spacing=3.6)
parts = [slurry, lface, rface, top, rise]

with L.figure(pen, (300, 330)):
    with pen.construction():
        pen.line([(20, HOR), (580, HOR - 1)], w=0.45, wobble=0.6, overshoot=8)
        for xn in (NEAR_L, NEAR_R):
            pen.line([(xn, NEAR_Y + 10), (VX, HOR - 20)], w=0.4, wobble=0.5, overshoot=6)
    sc = SketchScene(parts, pen, seed=SEED)
    sc.quick_hatch(slurry, t=0.5, w=0.5)
    sc.quick_hatch(top, t=0.3, w=0.55)
    sc.quick_hatch(lface, t=0.6, w=0.55)
    sc.quick_hatch(rface, t=0.5, w=0.55)
    sc.quick_hatch(rise, t=0.5, w=0.55)
    for p in (top, lface, rface):                                         # a roadway's edges by hand: a contour search rounds them
        c = p.ctrl
        for a, b in zip(range(len(c)), list(range(1, len(c))) + [0]):
            pen.line([c[a], c[b]], w=1.6, wobble=0.5, overshoot=2, passes=2, spread=0.5)
    sc.search_contour(rise, w=1.5, passes=(0.4, 1.0))
    # the courses of stone across the roadway, closer together toward the horizon, joints staggered
    ys = [HOR + 6 + (NEAR_Y - HOR - 6) * (k / 11) ** 1.9 for k in range(1, 12)]
    for k, y in enumerate(ys):
        xl, xr = at(y, NEAR_L), at(y, NEAR_R)
        pen.line([(xl, y), (xr, y + rng.uniform(-0.8, 0.8))], w=0.5 + 0.7 * (y - HOR) / 280, wobble=0.5)
        y2 = ys[k + 1] if k + 1 < len(ys) else NEAR_Y
        for j in range(1, 5):
            f = (j + (0.5 if k % 2 else 0)) / 5
            x = xl + (xr - xl) * f
            x2 = at(y2, NEAR_L) + (at(y2, NEAR_R) - at(y2, NEAR_L)) * f
            pen.line([(x, y), (x2, y2)], w=0.4 + 0.6 * (y - HOR) / 280, wobble=0.3)
    # towers on the far rise, small, one with a roofless top
    for x, h in ((VX - 34, 22), (VX - 8, 30), (VX + 30, 18), (VX + 58, 26)):
        pen.line([(x - 4, HOR - 14), (x - 4, HOR - 14 - h), (x + 4, HOR - 14 - h), (x + 4, HOR - 14)], w=0.9, wobble=0.15)
        pen.line([(x - 4, HOR - 14 - h), (x, HOR - 18 - h), (x + 4, HOR - 14 - h)], w=0.7, wobble=0.1)
    # slurry: flat dashes, wider at the foot, and a stone going in beside the roadway
    for k in range(70):
        y = HOR + 8 + (rng.random() ** 1.6) * (570 - HOR)
        x = rng.uniform(24, 576)
        if at(y, NEAR_L) - 40 < x < at(y, NEAR_R) + 40:
            continue
        ln = 6 + (y - HOR) * 0.18
        pen.line([(x, y), (x + ln, y + rng.uniform(-0.5, 0.5))], w=0.5, wobble=0.3)
    for r_ in (10, 22, 38):                                               # rings round a sinking block
        pen.ellipse(A(500, 442), r_ * 1.9, r_ * 0.45, w=0.8 - r_ * 0.008, turns=0.85, wobble=0.5)
    pen.line([A(484, 436), A(494, 428), A(512, 430), A(518, 438), A(500, 444), A(486, 442)], w=1.3, wobble=0.15)
    pen.line([A(492, 432), A(500, 436)], w=0.6, wobble=0.1)
    for k in range(4):
        pen.line([A(60 + k * 20, 388 + k * 14), A(120 + k * 26, 388 + k * 14)], w=0.5, wobble=0.5)
    pen.stroke(np.array([A(44, 300), A(46, 340)]), 0.8, taper=(0.2, 0.5), wobble=0.2)   # a stake or a rib standing out of it
    pen.stroke(np.array([A(60, 316), A(58, 350)]), 0.8, taper=(0.2, 0.5), wobble=0.2)


def s_block(pen):
    """A block of the roadway's stone, three faces."""
    pen.line([A(30, 70), A(86, 50), A(130, 66), A(130, 112), A(76, 134), A(30, 112), A(30, 70)], w=1.2, wobble=0.25, passes=2, spread=0.5)
    pen.line([A(30, 70), A(76, 88), A(130, 66)], w=1.0, wobble=0.2)
    pen.line([A(76, 88), A(76, 134)], w=1.0, wobble=0.2)
    for k in range(5):
        pen.stroke(np.array([A(36 + k * 6, 94 + k * 3), A(36 + k * 6, 112 + k * 2)]), 0.5, taper=(0.1, 0.2), wobble=0.2)


def s_rings(pen):
    """The rings left on the slurry by a stone going in."""
    for r_ in (14, 30, 48):
        pen.ellipse(A(76, 76), r_ * 1.3, r_ * 0.4, w=1.0 - r_ * 0.008, turns=0.9, wobble=0.5)
    pen.line([A(66, 74), A(76, 68), A(88, 72), A(80, 80), A(68, 80)], w=1.3, wobble=0.15)


def first_try(pen):
    pen.line([(20, 120), (120, 120)], w=0.9, wobble=0.5)
    pen.line([(50, 120), (68, 60)], w=0.9, wobble=0.4)
    pen.line([(92, 120), (76, 60)], w=0.9, wobble=0.4)


L.page(pen, {"block": (s_block, (20, 40, 140, 144)), "rings": (s_rings, (10, 40, 142, 112))},
       crossed_draw=(first_try, (20, 50, 124, 130)))
save(pen, os.environ.get("OUT", "entry_causeway"))
