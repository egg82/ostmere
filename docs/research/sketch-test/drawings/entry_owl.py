"""Journal entry `owl`: a large owl sitting upright on a ridge timber, seen from the front, head turned a little.
Run: bash render.sh entry_owl -> entry_owl_ink.png

Measured off a barn owl and a eagle owl, height H from the perch to the crown: here ~1.8 m, so the page scale is H = 380.
Head ~0.34 H across and flat-topped, merging into the body with no neck; the facial disc two overlapping circles ~0.27 H
across each, rimmed, the eyes small and set in the lower middle, the bill short and hooked, set between them. Body an egg
~0.45 H wide, the folded wings long narrow masses either side reaching nearly to the perch, the tail a short blunt
block behind. Feathered legs to the toes; toes ~0.13 H, three forward and one back, claws curved.
"""
import os
from journal import *

SEED = int(os.environ.get("SEED", 49))
pen = JournalPen(SEED)
L = Layout(int(os.environ.get("LAYOUT_SEED", 11)), "entries/entry_owl", text_scale=1.3)
A = lambda *p: np.array(p, float)
rng = np.random.default_rng(SEED)

CX, PERCH = 300, 452
BODY = (A(CX, 336), 84, 112, 0)
HEAD = (A(CX + 4, 206), 76, 58, 3)
DISC = [A(CX - 29, 212), A(CX + 33, 212)]
WINGS = [(A(CX - 70, 350), 26, 106, 7), (A(CX + 74, 350), 26, 106, -7)]
LEGS = [[A(CX - 26, 420), A(CX - 28, 444), A(CX - 30, PERCH - 4)], [A(CX + 28, 420), A(CX + 30, 444), A(CX + 32, PERCH - 4)]]
TOES = [[(A(*L_[-1]), A(L_[-1][0] + dx, PERCH + 14)) for dx in (-26, -4, 20)] for L_ in LEGS]

body = mk("body", [ell_poly(*BODY), ell_poly(*HEAD), tube([(CX, 250), (CX, 280)], [110, 140])], 14, z=3, tone=0.3,
          hatch_angle=84, hatch_spacing=4.4)
wings = [mk(f"wing{i}", [ell_poly(*w)], 5, z=4, tone=0.3, hatch_angle=80 + 10 * i, hatch_spacing=4.6) for i, w in enumerate(WINGS)]
legs = [mk(f"leg{i}", [tube(c, [20, 17, 15])] + [tube([t[0], t[1]], [7, 5]) for t in TOES[i]], 2, z=5, tone=0.2, lw=1.4)
        for i, c in enumerate(LEGS)]
beam = Part("beam", [(34, PERCH), (566, PERCH - 2), (566, PERCH + 30), (34, PERCH + 32)], z=2, tone=0.45, lw=1.8, n=2, smooth_contour=False)
beam.hatch_angle, beam.hatch_spacing = -4, 4.0
parts = [beam, body, *wings, *legs]

with L.figure(pen, (300, 340)):
    with pen.construction():
        pen.line([(CX, 140), (CX + 2, PERCH + 6)], w=0.5, wobble=0.8, overshoot=10)
        pen.line([(30, PERCH + 4), (570, PERCH)], w=0.45, wobble=0.6)
        for c, rx, ry, rot in (BODY, HEAD, *WINGS):
            hand_ellipse(pen, c, rx, ry, rot)
        for c in DISC:
            hand_ellipse(pen, c, 44, 46, 0)
        for c in LEGS:
            bones(pen, c)
    ink_figure(pen, parts, SEED, hatch_t=0.6, part_t={"body": 0.5, "wing0": 0.42, "wing1": 0.42, "beam": 0.55},
               cross={"wing0": (0.95, -50), "wing1": (0.95, 50)})
    # the facial disc: two rimmed circles meeting over the bill, a ruff of short strokes round the rim
    for k, c in enumerate(DISC):
        ts = np.linspace(np.pi / 2 + 0.3, 3 * np.pi / 2 + 0.35, 40) if k == 0 else np.linspace(-np.pi / 2 - 0.35, np.pi / 2 - 0.3, 40)
        pts = [c + (np.cos(t) * 44, np.sin(t) * 46) for t in ts]
        pen.line(pts, w=1.0, wobble=0.35, passes=2, spread=0.4)
        for t in np.linspace(0, 2 * np.pi, 34):
            q = c + (np.cos(t) * 44, np.sin(t) * 46)
            if abs(q[0] - CX - 2) < 8 and q[1] < 232:
                continue
            pen.stroke(np.array([q, q + (np.cos(t) * 8, np.sin(t) * 8)]), 0.5, taper=(0.1, 0.5), wobble=0.2)
        for t in np.linspace(0, 2 * np.pi, 16):                 # fine radiating strokes toward the eye
            q = c + (np.cos(t) * 30, np.sin(t) * 31)
            pen.stroke(np.array([q, c + (np.cos(t) * 12, np.sin(t) * 12)]), 0.4, taper=(0.1, 0.6), wobble=0.15)
    for c in (DISC[0] + (-2, 4), DISC[1] + (2, 4)):             # the eyes, small, dark
        pen.fill(catmull([c + (-4, 0), c + (0, -4), c + (4, 0), c + (0, 4)], True, 6))
        pen.ellipse(c, 7, 6.5, w=0.7, turns=1.0, wobble=0.2)
    pen.line([(CX - 2, 222), (CX + 6, 226), (CX + 4, 244), (CX - 1, 248), (CX - 4, 238)], w=1.3, wobble=0.2)   # the hooked bill
    pen.line([(CX - 2, 238), (CX + 4, 240)], w=0.6)
    # the breast: rows of scalloped feather edges, the wings' coverts, then the long primaries
    for j, y in enumerate(range(286, 424, 20)):
        half = 56 - abs(y - 340) * 0.12
        feather_row(pen, (CX - half, y), (CX + half, y + 2), 8, 12, 17, angle_off=90, w=0.8)
    for i, w in enumerate(WINGS):
        s = -1 if i == 0 else 1
        c = w[0]
        feather_row(pen, (c[0] - 16, c[1] - 70), (c[0] + 16, c[1] - 70), 3, 12, 14, angle_off=90, w=0.8)
        feather_row(pen, (c[0] - 16, c[1] - 40), (c[0] + 16, c[1] - 40), 3, 14, 14, angle_off=90, w=0.8)
        for k in range(4):
            b = A(c[0] + s * (k - 1.5) * 6, c[1] - 14 + k * 5)
            feather_blade(pen, b, b + (s * 3, 70 - k * 4), 12, w=0.9, round_tip=False, shaft=k == 1)
    pen.line([(CX - 16, 440), (CX - 22, 470)], w=0.9, wobble=0.3)                                   # the tail behind
    pen.line([(CX + 18, 440), (CX + 24, 470)], w=0.9, wobble=0.3)
    # feathered legs: stroked down to the toes; the toes grip, claws curve under the timber's edge
    for i, c in enumerate(LEGS):
        for y in range(int(c[0][1]) + 2, PERCH - 6, 6):
            x = np.interp(y, [c[0][1], PERCH], [c[0][0], c[-1][0]])
            pen.stroke(np.array([(x - 7, y), (x + 1, y + 5)]), 0.5, taper=(0.1, 0.5), wobble=0.15)
        for t0, t1 in TOES[i]:
            pen.stroke(np.array([t1, t1 + (0, 7), t1 + (-3 if t1[0] < t0[0] else 3, 13)]), 1.4, taper=(0.1, 0.9), wobble=0.1)
    # the timber: grain, a worn cap
    for k in range(7):
        y = PERCH + 6 + k * 4
        x0 = rng.uniform(40, 120)
        pen.line([(x0, y), (x0 + rng.uniform(90, 220), y + rng.uniform(-1, 1))], w=0.5, wobble=0.5)
    for k in range(4):
        x = 70 + k * 130 + rng.uniform(-10, 10)
        pen.line([(x, PERCH + 2), (x + 3, PERCH + 30)], w=0.7, wobble=0.3)
    pen.line([(34, PERCH + 32), (-10, PERCH + 70)], w=1.0, wobble=0.5)                              # the roof's slope either side
    pen.line([(566, PERCH + 32), (610, PERCH + 70)], w=1.0, wobble=0.5)


def s_face(pen):
    """The disc, front: two circles and the rim, bill and eyes."""
    for k, cx in enumerate((62, 112)):
        ts = np.linspace(np.pi / 2 + 0.3, 3 * np.pi / 2 + 0.35, 36) if k == 0 else np.linspace(-np.pi / 2 - 0.35, np.pi / 2 - 0.3, 36)
        pts = [A(cx + np.cos(t) * 40, 70 + np.sin(t) * 42) for t in ts]
        pen.line(pts, w=1.2, wobble=0.3, passes=2, spread=0.5)
        e = A(cx - 2 + k * 4, 76)
        pen.fill(catmull([e + (-3, 0), e + (0, -3), e + (3, 0), e + (0, 3)], True, 5))
        pen.ellipse(e, 6, 5.5, w=0.8, turns=1.0, wobble=0.2)
        for t in np.linspace(0, 2 * np.pi, 14):
            q = A(cx + np.cos(t) * 40, 70 + np.sin(t) * 42)
            pen.stroke(np.array([q, q + (np.cos(t) * 7, np.sin(t) * 7)]), 0.5, taper=(0.1, 0.5), wobble=0.2)
    pen.line([(84, 82), (92, 86), (90, 106), (85, 110), (82, 100)], w=1.2, wobble=0.2)


def s_foot(pen):
    """A foot from below: three toes forward and one back, each ending in a curved claw."""
    for tip in [(34, 120), (58, 132), (84, 126), (100, 70)]:
        base = A(62, 78)
        poly = tube([base, (base + A(*tip)) / 2 + (0, 3), tip], [13, 10, 7])
        pen.line(np.vstack([poly, poly[:1]]), w=1.0, wobble=0.25, passes=2, spread=0.5)
        pen.stroke(np.array([tip, A(*tip) + (-3, 8), A(*tip) + (-8, 12)]), 1.5, taper=(0.1, 0.8), wobble=0.1)
    pen.ellipse(A(62, 76), 14, 11, rot=0, w=1.0, turns=1.0, wobble=0.2)
    for y in range(34, 70, 6):
        pen.stroke(np.array([(54, y), (68, y + 2)]), 0.5, taper=(0.2, 0.3), wobble=0.1)


def first_try(pen):
    hand_ellipse(pen, (70, 80), 38, 52, 0, w=0.9, passes=2)
    hand_ellipse(pen, (70, 36), 30, 22, 0, w=0.9, passes=1)
    pen.line([(20, 140), (130, 140)], w=0.8)


L.page(pen, {"face": (s_face, (14, 20, 156, 118)), "foot": (s_foot, (20, 30, 112, 140))},
       crossed_draw=(first_try, (20, 20, 124, 146)))
save(pen, os.environ.get("OUT", "entry_owl"))
