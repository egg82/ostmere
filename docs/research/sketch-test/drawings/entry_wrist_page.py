"""Journal entry `wrist_page`: a forearm and open hand lying palm up on a table, and a single page laid flat beside the
wrist, covered in rows of marks. Run: bash render.sh entry_wrist_page -> entry_wrist_page_ink.png

Measured off my own forearm and a sheet of paper, hand length Hd (wrist crease to the middle fingertip) = 150: the palm
~0.55 Hd long and ~0.5 Hd across, the fingers ~0.45 to 0.55 Hd (the middle longest), each ~0.1 Hd wide and tapering,
slightly curled when relaxed; the thumb ~0.4 Hd from the palm's side; the wrist ~0.42 Hd across and the forearm
widening to ~0.55 Hd at the elbow end. The page is ~0.9 Hd across and ~1.3 Hd long, drawn as a slightly skewed
rectangle with one corner curled; rows of marks ~0.09 Hd tall, six or seven to a row. The marks are no script: each is
a few strokes put together differently. Three marks lie along the wrist's inner side, and the same three are ringed in a
row on the page.
"""
import os
from journal import *

SEED = int(os.environ.get("SEED", 33))
pen = JournalPen(SEED)
L = Layout(int(os.environ.get("LAYOUT_SEED", 58)), "entries/entry_wrist_page", text_scale=1.3)
A = lambda *p: np.array(p, float)
rng = np.random.default_rng(SEED)

WRIST = A(350, 372)
ARM = [A(582, 392), A(470, 382), WRIST]
PALM = (A(296, 368), 52, 44, 8)
FINGERS = [[A(262, 344), A(212, 318), A(172, 308)], [A(256, 358), A(200, 350), A(150, 354)],
           [A(256, 378), A(204, 388), A(158, 408)], [A(266, 394), A(230, 420), A(198, 446)]]
THUMB = [A(300, 336), A(262, 312), A(236, 296), A(222, 300)]
PAGE = [A(228, 108), A(504, 96), A(526, 262), A(246, 282)]

arm = mk("arm", [tube(ARM, [84, 70, 56]), ell_poly(*PALM)] + [tube(f, [22, 18, 11]) for f in FINGERS]
         + [tube(THUMB, [26, 21, 16, 12])], 3, z=3, tone=0.1, lw=1.8, hatch_angle=-70, hatch_spacing=3.6)
page = Part("page", PAGE, z=1, tone=0.05, lw=1.5, n=2, smooth_contour=False)
page.hatch_angle, page.hatch_spacing = 10, 4.2
parts = [ground_shadow(150, 560, 452, 7), arm]


def glyph_ring_bar(pen, o, s, w=1.2):
    pen.ellipse(o + (s * 0.5, s * 0.5), s * 0.42, s * 0.4, w=w, turns=1.05, wobble=0.15)
    pen.line([o + (0, s * 0.56), o + (s, s * 0.44)], w=w, wobble=0.1)


def glyph_hook(pen, o, s, w=1.2):
    pen.line(catmull([o + (s * 0.5, 0), o + (s * 0.5, s), o + (s * 0.1, s * 0.7)], False, 6), w=w, wobble=0.12)
    pen.line([o + (s * 0.5, s * 0.4), o + (s * 0.9, s * 0.3)], w=w, wobble=0.1)


def glyph_fork(pen, o, s, w=1.2):
    pen.line([o + (s * 0.1, 0), o + (s * 0.5, s * 0.6), o + (s * 0.9, 0)], w=w, wobble=0.1)
    pen.line([o + (s * 0.5, s * 0.6), o + (s * 0.5, s)], w=w, wobble=0.1)


GL = [glyph_ring_bar, glyph_hook, glyph_fork]


def page_mark(pen, o, s, w):
    k = rng.integers(0, 6)
    pts = [[(0.5, 0), (0.5, 1)], [(0.1, 0.5), (0.9, 0.5), (0.9, 0.9)], [(0.1, 0.1), (0.6, 0.5), (0.1, 0.9)],
           [(0, 0.9), (0.5, 0), (1, 0.9)], [(0.2, 0), (0.2, 1), (0.8, 1)], [(0.1, 0.3), (0.5, 0.1), (0.9, 0.3), (0.5, 0.9)]][k]
    pen.line(catmull(np.array([o + (x * s, y * s) for x, y in pts]) + rng.normal(0, 0.3, (len(pts), 2)), False, 6) if len(pts) > 2
             else np.array([o + (x * s, y * s) for x, y in pts]), w=w, wobble=0.15)
    if rng.random() < 0.4:
        pen.stroke(np.array([o + (s * 0.8, s * 1.1), o + (s * 0.85, s * 1.15)]), w, taper=(0.3, 0.3))


with L.figure(pen, (360, 300)):
    with pen.construction():
        pen.line([(60, 452), (580, 452)], w=0.45, wobble=0.6)
        pen.line([A(590, 390), A(250, 372)], w=0.5, wobble=0.8, overshoot=10)
        hand_ellipse(pen, *PALM)
        for f in FINGERS:
            bones(pen, f)
        bones(pen, THUMB)
    # the page: edges by hand, one corner curled, rows of marks
    sc = SketchScene([page, *parts[1:]], pen, seed=SEED)
    c = page.ctrl
    for a, b, w in ((0, 1, 1.4), (1, 2, 1.5), (2, 3, 1.6), (3, 0, 1.4)):
        pen.line([c[a], c[b]], w=w, wobble=0.5, overshoot=3, passes=2, spread=0.4)
    pen.line([PAGE[2] + (-26, 0), PAGE[2] + (-20, -22), PAGE[2] + (4, -16)], w=1.1, wobble=0.2)      # the curled corner
    for k in range(4):
        pen.stroke(np.array([PAGE[2] + (-22 + k * 5, -2), PAGE[2] + (-14 + k * 5, -14)]), 0.5, taper=(0.1, 0.3))
    ROWS = 6
    for r in range(ROWS):
        for k in range(7):
            u = (k + 0.5) / 7.5
            top = PAGE[0] * (1 - u) + PAGE[1] * u
            bot = PAGE[3] * (1 - u) + PAGE[2] * u
            o = top * (1 - (r + 0.5) / (ROWS + 0.2)) + bot * ((r + 0.5) / (ROWS + 0.2)) - (7, 8)
            if r == 3 and k in (1, 3, 5):
                GL[(k - 1) // 2](pen, o, 15, w=1.2)
                hand_ellipse(pen, o + (7.5, 7.5), 15, 14, 0, w=0.55, passes=1)             # ringed
            else:
                page_mark(pen, o, 13, 1.0)
    ink_figure(pen, parts, SEED, hatch_t=0.6, form_parts=("arm",), part_t={"arm": 0.55})
    # the hand: fingernails seen from the palm side are not drawn; creases, the thumb's pad, knuckle folds
    for f in FINGERS:
        for t in (0.35, 0.65):
            q = f[0] * (1 - t) + f[2] * t
            n = (f[2] - f[0]) / np.linalg.norm(f[2] - f[0])
            nv = A(-n[1], n[0]) * 6
            pen.stroke(np.array([q + nv, q - nv]), 0.6, taper=(0.1, 0.1), wobble=0.1)
    pen.line(catmull([A(318, 380), A(292, 372), A(268, 380)], False, 6), w=0.8, wobble=0.2)             # a palm crease
    pen.line(catmull([A(310, 392), A(284, 398), A(262, 394)], False, 6), w=0.7, wobble=0.2)
    for i, g in enumerate(GL):                                                                           # the marks along the wrist, small, in a row
        g(pen, A(392 + i * 34, 366), 18, w=1.5)
    pen.line([A(350, 340), A(420, 346), A(520, 350)], w=0.6, wobble=0.5)                                  # a vein along the forearm's edge


def s_marks(pen):
    """The three marks, copied larger."""
    for i, g in enumerate(GL):
        g(pen, A(18 + i * 56, 24), 32, w=1.4)
    pen.line([(10, 76), (180, 78)], w=0.6, wobble=0.5)


def s_page(pen):
    """A row on the page, the three marks ringed."""
    for k in range(7):
        if k in (1, 3, 5):
            GL[(k - 1) // 2](pen, A(14 + k * 24, 30), 16, w=1.2)
            hand_ellipse(pen, A(22 + k * 24, 38), 14, 13, 0, w=0.7, passes=1)
        else:
            page_mark(pen, A(14 + k * 24, 30), 14, 1.0)


def first_try(pen):
    hand_ellipse(pen, (80, 76), 44, 34, 0, w=0.9, passes=2)
    for k in range(4):
        pen.line([(40 - k * 6, 60 + k * 12), (6 - k * 6, 56 + k * 14)], w=0.8)


L.page(pen, {"marks": (s_marks, (4, 14, 190, 84)), "row": (s_page, (6, 20, 190, 64))},
       crossed_draw=(first_try, (-20, 36, 128, 116)))
save(pen, os.environ.get("OUT", "entry_wrist_page"))
