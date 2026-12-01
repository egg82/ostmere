"""Journal entry `raider`. Run: bash render.sh entry_raider -> entry_raider_ink.png

Ratios, head height H = 250 from crown to chin: head width ~0.72 H; eyes on the mid line, one eye's width apart (~0.2 H each);
nose base at ~0.68 H, mouth at ~0.8 H, mouth width ~0.35 H; neck ~0.45 H wide; ears between brow line and nose base.
Description and the words on the page: content/team/week-eight/sketches/.
"""
import os
from journal import *

SEED = int(os.environ.get("SEED", 61))
pen = JournalPen(SEED)
L = Layout(int(os.environ.get("LAYOUT_SEED", 17)), "../../../../content/team/week-eight/sketches/raider", text_scale=1.3)
A = lambda *p: np.array(p, float)
rng = np.random.default_rng(SEED)

CX, TOP, CHIN = 300, 130, 380
SKULL = (A(CX, 232), 90, 104, 0)
JAW = tube([A(CX - 62, 280), A(CX - 36, 352), A(CX, CHIN - 4), A(CX + 36, 352), A(CX + 62, 280)], [34, 40, 46, 40, 34])
EYE = [A(CX - 38, 242), A(CX + 38, 242)]

face = mk("face", [ell_poly(*SKULL), JAW], 16, z=4, tone=0.05, hatch_angle=62, hatch_spacing=4.6)
hood = mk("hood", [ell_poly(A(CX, 236), 128, 142, 0), tube([A(CX - 116, 270), A(CX - 124, 360), A(CX - 150, 440)], [40, 56, 80]),
                   tube([A(CX + 116, 270), A(CX + 124, 360), A(CX + 150, 440)], [40, 56, 80])], 14, z=2, tone=0.4, lw=1.9,
          hatch_angle=68, hatch_spacing=3.4)
cloak = mk("cloak", [ell_poly(A(CX, 520), 232, 56, 0), ell_poly(A(CX, 470), 150, 50, 0), ell_poly(A(CX - 130, 495), 80, 50, 10), ell_poly(A(CX + 130, 495), 80, 50, -10)], 20, z=1, tone=0.45, lw=1.7,
           hatch_angle=-35, hatch_spacing=3.4)
neck = mk("neck", [tube([A(CX, 360), A(CX, 430)], [96, 110])], 6, z=3, tone=0.3, hatch_angle=82, hatch_spacing=3.8)
parts = [cloak, hood, neck, face]

with L.figure(pen, (300, 320)):
    with pen.construction():
        pen.line([(CX, 110), (CX, 470)], w=0.45, wobble=0.5, overshoot=8)
        pen.line([(CX - 110, 242), (CX + 110, 240)], w=0.45, wobble=0.6, overshoot=6)
        hand_ellipse(pen, SKULL[0], SKULL[1], SKULL[2], 0)
        hand_ellipse(pen, A(CX, 330), 58, 54, 0)
    ink_figure(pen, parts, SEED, hatch_t=0.6, part_t={"face": 0.3, "neck": 0.5, "hood": 0.55, "cloak": 0.55})
    # brow, eyes under a heavy lid
    for k, c in enumerate(EYE):
        s = -1 if k == 0 else 1
        pen.line([c + (-24, -14), c + (0, -20), c + (26, -12)] if s > 0 else [c + (-26, -12), c + (0, -20), c + (24, -14)], w=1.6, wobble=0.2)
        pen.line([c + (-18, 0), c + (0, -7), c + (18, 0), c + (0, 6), c + (-18, 0)], w=1.0, wobble=0.15)
        pen.fill(catmull([c + (-4, -1), c + (0, -5), c + (4, -1), c + (0, 3)], True, 5))
        pen.line([c + (-18, 8), c + (0, 13), c + (16, 8)], w=0.6, wobble=0.2)
    # nose, mouth, ear
    pen.line([(CX - 6, 250), (CX - 10, 296), (CX - 20, 312), (CX - 4, 320)], w=1.2, wobble=0.2)
    pen.line([(CX + 8, 312), (CX + 22, 308), (CX + 16, 296)], w=1.0, wobble=0.2)
    pen.line([(CX - 30, 340), (CX - 8, 346), (CX + 12, 345), (CX + 32, 338)], w=1.5, wobble=0.15)
    pen.line([(CX - 10, 350), (CX + 8, 351)], w=0.7, wobble=0.15)
    for s in (-1, 1):
        e = CX + s * 90
        pen.line([(e, 236), (e + s * 14, 250), (e + s * 10, 290), (e, 306)], w=1.2, wobble=0.2)
    # the ash: finger-wide smears across the cheeks and brow, each a few strokes dragged one way
    def smear(p0, p1, n=4, wd=1.4):
        p0, p1 = A(*p0), A(*p1)
        d = p1 - p0
        nrm = A(-d[1], d[0]) / np.linalg.norm(d)
        for k in range(n):
            o = nrm * (k - (n - 1) / 2) * 3.4 + rng.normal(0, 0.6, 2)
            pen.stroke(np.array([p0 + o, (p0 + p1) / 2 + o + rng.normal(0, 1.2, 2), p1 + o * 1.1]), wd, taper=(0.1, 0.5), wobble=0.3)
    smear((CX - 84, 252), (CX - 30, 300), 5)
    smear((CX + 80, 258), (CX + 26, 306), 5)
    smear((CX - 52, 190), (CX + 50, 186), 4)
    smear((CX - 14, 355), (CX + 10, 374), 3)
    for k in range(26):                                                    # fine ash grit
        q = A(CX + rng.uniform(-70, 70), rng.uniform(190, 360))
        pen.stroke(np.array([q, q + (rng.uniform(-3, 3), rng.uniform(1, 4))]), 0.6, taper=(0.2, 0.3))
    # the cloth's folds, falling from the hood's edge
    for k in range(7):
        x = 120 + k * 60 + rng.uniform(-8, 8)
        pen.line([(x, 470 + rng.uniform(0, 20)), (x + rng.uniform(-12, 12), 560)], w=0.8, wobble=0.4)
    for s_ in (-1, 1):
        pen.line([(CX + s_ * 112, 200), (CX + s_ * 124, 300), (CX + s_ * 150, 400)], w=0.9, wobble=0.3)


def s_eye(pen):
    """One eye and the heavy lid over it, large."""
    pen.line([A(20, 50), A(70, 30), A(124, 48)], w=1.8, wobble=0.2)
    pen.line([A(30, 72), A(72, 52), A(114, 72), A(72, 90), A(30, 72)], w=1.2, wobble=0.15)
    pen.fill(catmull([A(66, 72), A(72, 62), A(78, 72), A(72, 82)], True, 6))
    pen.line([A(30, 98), A(72, 108), A(112, 98)], w=0.7, wobble=0.2)
    for k in range(3):
        pen.stroke(np.array([A(34 + k * 30, 124), A(50 + k * 30, 134)]), 1.1, taper=(0.1, 0.5), wobble=0.3)


def s_streaks(pen):
    """Four drag marks, side by side."""
    for k in range(4):
        x = 30 + k * 18
        pen.stroke(np.array([A(x, 24), A(x + 4, 70), A(x + 12, 118)]), 2.2, taper=(0.1, 0.5), wobble=0.4)
    pen.line([(20, 140), (120, 140)], w=0.6, wobble=0.5)


def first_try(pen):
    hand_ellipse(pen, (70, 80), 44, 56, 0, w=0.9, passes=2)
    pen.line([(70, 30), (70, 140)], w=0.6)
    pen.line([(24, 76), (116, 76)], w=0.6)


L.page(pen, {"eye": (s_eye, (14, 20, 130, 140)), "streaks": (s_streaks, (14, 14, 126, 148))},
       crossed_draw=(first_try, (20, 20, 124, 142)))
save(pen, os.environ.get("OUT", "entry_raider"))
