"""Journal entry `pot`: a cooking pot turned bottom up on the top of a gate post, a row of unreadable marks across its
base. Run: bash render.sh entry_pot -> entry_pot_ink.png

A place's object, so measured off a household pot and a fence post, pot diameter P: height ~0.7 P, wall straight and
tapering ~8 percent to the base, the rim rolled and ~1.1 P across, one bail on lugs a third of the way down each side
and hanging to one side. The post is ~0.35 P square and stands ~2.2 P; the pot overhangs it all round. The page is
seen from a little above, so the base draws as an ellipse 0.4 as deep as it is wide, and the marks on it are
foreshortened the same way. The marks are no script: each is a few strokes (a stem, a hook, a dot, a bar) put together
differently, in one hand, so they read as writing without being any.
"""
import os
from journal import *

SEED = int(os.environ.get("SEED", 47))
pen = JournalPen(SEED)
L = Layout(int(os.environ.get("LAYOUT_SEED", 84)), "entries/entry_pot", text_scale=1.3)
A = lambda *p: np.array(p, float)
rng = np.random.default_rng(SEED)

GROUND, CX = 520, 300
DEPTH = 0.4
BASE, RIM = A(CX, 236), A(CX, 326)
R_BASE, R_RIM = 92, 104
POST_TOP = A(CX, 330)

pot = mk("pot", [ell_poly(BASE, R_BASE, R_BASE * DEPTH, 0), tube([BASE, RIM], [2 * R_BASE, 2 * (R_RIM - 2)]),
                 ell_poly(RIM, R_RIM, R_RIM * DEPTH, 0)], 5, z=3, tone=0.35, lw=2.0, hatch_angle=-62, hatch_spacing=3.6)
post = mk("post", [tube([POST_TOP, (CX, GROUND - 6)], [78, 84])], 3, z=1, tone=0.2, lw=1.8, hatch_angle=84, hatch_spacing=4.0)
parts = [ground_shadow(210, 400, GROUND + 6, 9), post, pot]


def on_base(u, v):
    """A point on the base: u across (-1..1 of the radius), v down the page's depth, foreshortened."""
    return A(BASE[0] + u * R_BASE * 0.8, BASE[1] + v * R_BASE * 0.8 * DEPTH)


GLYPHS = [  # each: strokes as lists of (x, y) in a unit box, y down
    [[(0.5, 0.0), (0.5, 1.0)], [(0.5, 0.35), (0.9, 0.2), (0.9, 0.0)]],
    [[(0.1, 0.1), (0.1, 0.9)], [(0.1, 0.5), (0.8, 0.5)], [(0.8, 0.3), (0.8, 0.8)]],
    [[(0.2, 0.0), (0.6, 0.5), (0.2, 1.0)], [(0.8, 0.5), (0.85, 0.52)]],
    [[(0.0, 0.8), (0.5, 0.0), (1.0, 0.8)], [(0.2, 0.55), (0.8, 0.55)]],
    [[(0.5, 0.0), (0.5, 0.7)], [(0.1, 0.9), (0.5, 0.7), (0.9, 0.9)], [(0.5, 0.2), (0.0, 0.3)]],
    [[(0.1, 0.0), (0.1, 1.0)], [(0.1, 0.1), (0.9, 0.1)], [(0.9, 0.1), (0.9, 0.6), (0.4, 0.6)]],
    [[(0.0, 0.5), (0.4, 0.5), (0.4, 0.0)], [(0.4, 0.5), (0.9, 1.0)]],
]


def glyph(pen, g, origin, size, squash=1.0, w=1.2):
    """One mark drawn into a box of size px at origin, its y squashed by `squash` (the base's foreshortening)."""
    for st in g:
        pts = np.array([origin + (x * size, y * size * squash) for x, y in st]) + pen.rng.normal(0, 0.25, (len(st), 2))
        pen.line(catmull(pts, False, 6) if len(pts) > 2 else pts, w=w, wobble=0.25)


with L.figure(pen, (300, 340)):
    with pen.construction():
        pen.line([(CX, 190), (CX, GROUND + 4)], w=0.45, wobble=0.5, overshoot=8)
        hand_ellipse(pen, BASE, R_BASE, R_BASE * DEPTH, 0)
        hand_ellipse(pen, RIM, R_RIM, R_RIM * DEPTH, 0)
        pen.line([(150, GROUND + 4), (460, GROUND)], w=0.45, wobble=0.6)
    ink_figure(pen, parts, SEED, hatch_t=0.55, part_t={"pot": 0.42, "post": 0.5}, cross={"pot": (0.9, -20)})
    # the base: its inner ring, a patch of soot smeared where the writing is not, the marks across it
    pen.line([BASE + (np.cos(t) * (R_BASE - 9), np.sin(t) * (R_BASE - 9) * DEPTH) for t in np.linspace(0, 2 * np.pi, 40)],
             w=0.8, wobble=0.25, passes=2, spread=0.4)
    for k in range(34):                                                    # the soot, rubbed round the edge of the base
        t = rng.uniform(0, 2 * np.pi)
        r = rng.uniform(0.82, 0.95)
        a = on_base(np.cos(t) * r, np.sin(t) * r * 1.0)
        pen.stroke(np.array([a, a + (rng.uniform(-9, 9), rng.uniform(-1.5, 1.5))]), 0.7, taper=(0.1, 0.4), wobble=0.3)
    for i, g in enumerate(GLYPHS[:5]):
        u = -0.7 + i * 0.34
        glyph(pen, g, on_base(u, -0.42 + 0.05 * i - 0.12 * np.sin(i)), 26, squash=0.8, w=1.4)
    pen.line([RIM + (np.cos(t) * (R_RIM - 7), np.sin(t) * (R_RIM - 7) * DEPTH + 7) for t in np.linspace(0.15, np.pi - 0.15, 24)],
             w=0.7, wobble=0.25)                                              # the rolled rim's lower edge
    # the dent, the lugs and the bail, the rolled rim
    pen.line([(CX + 30, 336), (CX + 46, 344), (CX + 58, 342)], w=0.8, wobble=0.3)
    pen.line([(CX + 24, 326), (CX + 46, 322)], w=0.6, wobble=0.3)
    for sx in (-1, 1):
        lug = A(CX + sx * 97, 288)
        pen.ellipse(lug, 5, 4.4, rot=0, w=1.3, turns=1.1, wobble=0.2)
    pen.line(catmull([A(CX - 97, 288), A(CX - 128, 300), A(CX - 150, 330), A(CX - 150, 372), A(CX - 138, 408)], False, 10),
             w=1.4, wobble=0.3, passes=2, spread=0.5)                      # the bail, hanging down one side
    pen.line(catmull([A(CX + 97, 288), A(CX + 60, 262), A(CX + 20, 258)], False, 8), w=1.1, wobble=0.3)    # and the rest of it across the base
    # the post: grain, a split, frost along the top
    for x in (-28, -10, 8, 28):
        pen.line([(CX + x, 352), (CX + x + rng.uniform(-3, 3), 440), (CX + x + rng.uniform(-3, 3), 508)], w=0.6, wobble=0.5)
    pen.line([(CX - 4, 360), (CX + 2, 392), (CX - 2, 420)], w=0.9, wobble=0.2)
    for k in range(8):
        x = CX - 36 + k * 9 + rng.uniform(-2, 2)
        pen.stroke(np.array([(x - 4, 348 + rng.uniform(0, 4)), (x + 4, 349 + rng.uniform(0, 4))]), 0.55, taper=(0.2, 0.3), wobble=0.3)


def s_marks(pen):
    """The marks, copied flat and larger, in a row."""
    for i, g in enumerate(GLYPHS[:5]):
        glyph(pen, g, A(14 + i * 34, 30 + (i % 2) * 3), 26, w=1.3)
    pen.line([(8, 78), (184, 80)], w=0.6, wobble=0.5)


def s_rim(pen):
    """The rim in section: the wall, and its edge rolled over on itself."""
    pen.line(catmull([A(40, 150), A(42, 90), A(46, 52), A(62, 34), A(88, 36), A(94, 54), A(80, 62), A(70, 52)], False, 10),
             w=1.3, wobble=0.25, passes=2, spread=0.5)
    pen.line([(52, 150), (54, 92), (57, 62)], w=0.9, wobble=0.25)
    for y in range(60, 150, 10):
        pen.stroke(np.array([(42, y), (52, y + 8)]), 0.5, taper=(0.2, 0.2), wobble=0.1)


def first_try(pen):
    hand_ellipse(pen, (80, 50), 60, 18, 0, w=0.9, passes=2)
    pen.line([(20, 50), (28, 120), (130, 120), (140, 50)], w=0.8)
    pen.line([(80, 120), (80, 150)], w=0.8)


L.page(pen, {"marks": (s_marks, (4, 20, 190, 84)), "rim": (s_rim, (30, 28, 100, 154))},
       crossed_draw=(first_try, (14, 28, 146, 152)))
save(pen, os.environ.get("OUT", "entry_pot"))
