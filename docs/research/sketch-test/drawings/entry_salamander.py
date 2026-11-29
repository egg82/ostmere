"""Journal entry `salamander`: a stocky salamander the length of a forearm and a half, side on, on bare ground, head
turned a little toward the viewer. Run: bash render.sh entry_salamander -> entry_salamander_ink.png

Measured off a fire salamander and an axolotl, snout-to-vent length B (here 330): head ~0.2 B long and flat, wider than
deep, blunt at the snout; trunk depth ~0.2 B, a little deeper at the belly; tail ~0.8 B, deep and flattened at the root
and tapering to a point, held in a low curve; legs short, ~0.25 B from the body to the ground, held out sideways and
bent at the elbow and knee, the fore foot with four toes and the hind foot with five. Costal grooves ~0.04 B apart
along the flank. Three branched gill stalks each side behind the head, each ~0.2 B long and fringed on one side.
"""
import os
from journal import *

SEED = int(os.environ.get("SEED", 51))
pen = JournalPen(SEED)
L = Layout(int(os.environ.get("LAYOUT_SEED", 11)), "entries/entry_salamander", text_scale=1.3)
A = lambda *p: np.array(p, float)
rng = np.random.default_rng(SEED)

GROUND = 462
HEAD = (A(124, 388), 50, 30, -4)
SPINE = [A(160, 372), A(230, 362), A(310, 364), A(390, 372)]
TAIL = [A(390, 372), A(460, 384), A(516, 392), A(558, 376), A(570, 344)]
FORE = [A(206, 396), A(176, 424), A(152, GROUND - 6)]
HIND = [A(386, 398), A(418, 426), A(440, GROUND - 6)]
FAR_FORE = [A(238, 394), A(250, 424), A(262, GROUND - 14)]
FAR_HIND = [A(346, 394), A(334, 422), A(326, GROUND - 14)]
GILLS = [[A(178, 350), A(176, 306), A(150, 268)], [A(186, 352), A(206, 306), A(214, 262)], [A(194, 356), A(238, 326), A(262, 294)]]

body = mk("body", [ell_poly(*HEAD), tube(SPINE, [74, 92, 96, 78]), tube([A(150, 386), A(180, 380)], [58, 74]),
                   tube(TAIL, [70, 48, 28, 14, 4])], 12, z=3, tone=0.3, lw=1.9, hatch_angle=-18, hatch_spacing=3.8)
near = [mk("fore", limb(FORE, [28, 21, 17], knuckles=[(1, 11)]) + [ell_poly(FORE[2] + (-8, 4), 16, 7)], 3, z=4, tone=0.15, lw=1.5),
        mk("hind", limb(HIND, [30, 22, 17], knuckles=[(1, 12)]) + [ell_poly(HIND[2] + (10, 4), 18, 7)], 3, z=4, tone=0.15, lw=1.5)]
far = [mk("ffore", limb(FAR_FORE, [22, 16, 13]), 3, z=1, tone=0.4, lw=1.3), mk("fhind", limb(FAR_HIND, [24, 17, 13]), 3, z=1, tone=0.4, lw=1.3)]
parts = [ground_shadow(110, 500, GROUND + 6, 8), *far, body, *near]

with L.figure(pen, (330, 370)):
    with pen.construction():
        pen.line([A(70, 392), A(180, 366), A(310, 354), A(450, 384), A(572, 340)], w=0.5, wobble=1.0, overshoot=10)
        pen.line([(60, GROUND + 4), (620, GROUND - 2)], w=0.45, wobble=0.6)
        hand_ellipse(pen, *HEAD)
        hand_ellipse(pen, A(250, 372), 100, 40, -2)
        hand_ellipse(pen, A(360, 380), 70, 36, 3)
        for c in (FORE, HIND, FAR_FORE, FAR_HIND):
            bones(pen, c)
    ink_figure(pen, parts, SEED, hatch_t=0.6, form_parts=("body",), part_t={"body": 0.5, "fore": 0.55, "hind": 0.55},
               cross={"ffore": (0.9, 25), "fhind": (0.9, 25)})
    pen.line([A(166, 392), A(150, 404), A(112, 404), A(92, 398)], w=0.8, wobble=0.2)             # the mouth line
    pen.fill(catmull([A(120, 368), A(127, 365), A(130, 371), A(123, 373)], True, 5))              # the eye, on the head's top
    pen.ellipse(A(125, 369), 6.5, 5.5, w=0.7, turns=1.0, wobble=0.2)
    pen.stroke(np.array([A(88, 388), A(86, 390)]), 0.9, taper=(0.3, 0.3))                         # nostril
    for g in GILLS:                                                                               # branched, fringed stalks
        c = catmull(g, False, 10)
        pen.line(c, w=1.1, wobble=0.25, passes=2, spread=0.4)
        nr = normals(c)
        for i in range(2, len(c) - 1, 2):
            f = 1.0 - i / len(c)
            pen.stroke(np.array([c[i], c[i] + nr[i] * (8 + 18 * f) + (0, -4)]), 0.7, taper=(0.1, 0.5), wobble=0.2)
            pen.stroke(np.array([c[i], c[i] - nr[i] * (4 + 8 * f)]), 0.5, taper=(0.1, 0.5), wobble=0.2)
    for g in GILLS:                                                                               # the glow: short strokes thrown off the tips
        tip = g[-1]
        for k in range(7):
            a = np.radians(-100 + k * 28 + rng.uniform(-5, 5))
            pen.stroke(np.array([tip + (np.cos(a) * 14, np.sin(a) * 14), tip + (np.cos(a) * 26, np.sin(a) * 26)]), 0.5, taper=(0.1, 0.5), wobble=0.1)
    for x in range(204, 372, 13):                                                                 # costal grooves across the flank
        top = 372 + 7 * np.sin((x - 204) / 60)
        pen.stroke(np.array([(x, top - 2), (x + 3, top + 14), (x + 1, top + 26)]), 0.55, taper=(0.1, 0.4), wobble=0.2)
    pen.line(catmull([A(170, 344), A(240, 330), A(320, 332), A(394, 344), A(470, 366), A(520, 376)], False, 12),
             w=0.8, wobble=0.4)                                                                   # the ridge along back and tail
    for k in range(6):                                                                            # bars across the tail
        x = 420 + k * 22
        y = np.interp(x, [390, 460, 516, 558], [372, 384, 392, 376])
        pen.stroke(np.array([(x, y - 14 + k * 1.5), (x + 3, y + 10 - k)]), 0.8, taper=(0.1, 0.1), wobble=0.2)
    for q, d in ((FORE[2], -1), (HIND[2], 1)):                                                    # toes, splayed
        base = q + (d * 6, 2)
        for k in range(4 if d < 0 else 5):
            tip = base + (d * (10 + k * 4) + (k - 2) * -d * 0, 0) + (d * 6, -k * 1.5 + 2)
            pen.stroke(np.array([base + (0, -3 + k), tip + (d * 6, 3)]), 1.1, taper=(0.1, 0.5), wobble=0.15)


def s_gill(pen):
    """One gill stalk, branched and fringed down one side."""
    c = catmull([A(30, 170), A(44, 120), A(66, 74), A(100, 40)], False, 14)
    pen.line(c, w=1.5, wobble=0.25, passes=2, spread=0.5)
    nr = normals(c)
    for i in range(3, len(c) - 1, 2):
        pen.stroke(np.array([c[i], c[i] + nr[i] * 16 + (0, -4)]), 0.8, taper=(0.1, 0.5), wobble=0.2)
    pen.line([c[len(c) // 2], c[len(c) // 2] + (30, -14), c[len(c) // 2] + (46, -30)], w=1.0, wobble=0.25)


def s_foot(pen):
    """The hind foot from above: five toes, a webless sole, the short claws none."""
    pen.ellipse(A(60, 100), 22, 16, rot=-10, w=1.2, turns=1.0, wobble=0.3)
    for k, tip in enumerate([(14, 56), (34, 40), (62, 34), (88, 42), (104, 66)]):
        poly = tube([A(60 + (k - 2) * 7, 92), (A(60 + (k - 2) * 7, 92) + A(*tip)) / 2, A(*tip)], [12, 9, 6])
        pen.line(np.vstack([poly, poly[:1]]), w=1.0, wobble=0.25, passes=2, spread=0.5)


def first_try(pen):
    hand_ellipse(pen, (84, 80), 62, 24, 0, w=0.9, passes=2)
    hand_ellipse(pen, (28, 78), 20, 14, 0, w=0.8, passes=1)
    pen.line([(140, 86), (190, 96), (210, 80)], w=0.8)
    for x in (56, 90, 120):
        pen.line([(x, 100), (x - 6, 124)], w=0.8)


L.page(pen, {"gill": (s_gill, (14, 30, 130, 180)), "foot": (s_foot, (4, 22, 118, 118))},
       crossed_draw=(first_try, (10, 50, 214, 128)))
save(pen, os.environ.get("OUT", "entry_salamander"))
