"""Journal entry `chamber` (places): the end wall of a small cut room seen square on, a low doorway in it, a cot along
the wall and a cup on the floor, marks scratched on the wall above the cot. Run: bash render.sh entry_chamber ->
entry_chamber_ink.png

A place, built in metres at 150 px to the metre and drawn straight on, as the cellar's room is: a cot ~1.9 m long, 0.6 m
wide and 0.45 m to the top of the frame, its mattress ~0.1 m thick; a doorway ~0.7 m wide and 1.3 m to the lintel, the
lintel a single stone ~0.25 m deep; a cup ~0.1 m across and 0.12 m tall on the floor; the wall tool-cut, its face
ridged by the chisel. The cot's far rail is drawn 24 px up and right of the near rail, which is all the depth it gets.
The marks are in groups of five, four strokes and a slash, scratched at a hand's height over the cot; the last group is
short. The sign over the door is no script: a ring, a bar through it and three dots.
"""
import os
from journal import *

SEED = int(os.environ.get("SEED", 30))
pen = JournalPen(SEED)
L = Layout(int(os.environ.get("LAYOUT_SEED", 44)), "entries/entry_chamber", text_scale=1.3)
A = lambda *p: np.array(p, float)
rng = np.random.default_rng(SEED)

FLOOR, WALL_TOP, X0, X1 = 452, 120, 36, 564
DOOR_L, DOOR_R, LINTEL = 396, 502, 252
COT_L, COT_R, RAIL = 62, 340, 396
OFF = A(24, -14)

wall = Part("wall", [A(X0, WALL_TOP), A(X1, WALL_TOP + 6), A(X1, FLOOR), A(X0, FLOOR)], z=1, tone=0.1, lw=1.6, n=2, smooth_contour=False)
dark = Part("dark", [A(DOOR_L, FLOOR), A(DOOR_L, LINTEL + 8), A(DOOR_R, LINTEL + 8), A(DOOR_R, FLOOR)], z=2, tone=0.95, lw=1.2, n=2, smooth_contour=False)
lintel = Part("lintel", [A(DOOR_L - 16, LINTEL + 8), A(DOOR_R + 16, LINTEL + 8), A(DOOR_R + 16, LINTEL - 34), A(DOOR_L - 16, LINTEL - 34)],
              z=3, tone=0.3, lw=1.6, n=2, smooth_contour=False)
mat = Part("mat", [A(COT_L, RAIL - 18), A(COT_R, RAIL - 18), A(COT_R, RAIL), A(COT_L, RAIL)], z=4, tone=0.25, lw=1.6, n=2, smooth_contour=False)
cup = mk("cup", [tube([A(372, FLOOR - 44), A(372, FLOOR - 4)], [38, 26]), ell_poly(A(372, FLOOR - 44), 19, 6), ell_poly(A(372, FLOOR - 4), 13, 4)],
         2, z=5, tone=0.2, lw=1.5)
for p, a, sp in ((wall, -10, 3.8), (dark, -62, 2.6), (lintel, -35, 3.0), (mat, 20, 3.2)):
    p.hatch_angle, p.hatch_spacing = a, sp

with L.figure(pen, (300, 300)):
    with pen.construction():
        pen.line([(X0 - 10, FLOOR + 2), (X1 + 10, FLOOR)], w=0.45, wobble=0.6)
        pen.line([(DOOR_L, FLOOR), (DOOR_L, LINTEL - 40)], w=0.4, wobble=0.5, overshoot=8)
        pen.line([(DOOR_R, FLOOR), (DOOR_R, LINTEL - 40)], w=0.4, wobble=0.5, overshoot=8)
        pen.line([(COT_L, RAIL), (COT_R + 24, RAIL - 24)], w=0.4, wobble=0.6, overshoot=6)
    sc = SketchScene([wall, dark, lintel, mat, cup], pen, seed=SEED)
    for p, t in ((wall, 0.78), (dark, 0.2), (mat, 0.5)):
        sc.quick_hatch(p, t=t, w=0.6)
    sc.quick_hatch(lintel, t=0.5, w=0.6, ext=0.5)
    sc.quick_hatch(dark, t=0.35, angle=25, spacing=3.0, w=0.5)
    sc.quick_hatch(cup, t=0.5, w=0.6)
    sc.search_contour(cup, w=1.7, passes=(0.35, 0.5, 1.0))
    sc.quick_hatch(dark, t=0.6, angle=-30, spacing=2.8, w=0.5)
    for a, b, w in ((0, 1, 1.5), (1, 2, 1.7), (2, 3, 1.9), (3, 0, 1.7)):      # the wall's edges by hand: a contour search rounds a box
        pen.line([wall.ctrl[a], wall.ctrl[b]], w=w, wobble=0.9, overshoot=4, passes=2, spread=0.5)
    c = lintel.ctrl                                                    # the lintel by hand, so its ends stay square
    for a, b, w in ((0, 1, 1.3), (3, 2, 2.0), (0, 3, 1.2), (1, 2, 1.4)):
        pen.line([c[a], c[b]], w=w, wobble=0.6, overshoot=3)
    d = dark.ctrl                                                      # the doorway: jambs heavy on the dark side
    pen.line([d[0], d[1]], w=2.0, wobble=0.5, overshoot=2)
    pen.line([d[3], d[2]], w=1.4, wobble=0.5, overshoot=2)
    for q in range(5):                                                 # the chisel's ridges across the wall
        y = 150 + q * 56 + rng.uniform(-6, 6)
        for x0 in np.arange(X0 + 10, X1 - 40, 90):
            if DOOR_L - 30 < x0 < DOOR_R + 10 and y > LINTEL - 40:
                continue
            pen.line([(x0, y), (x0 + rng.uniform(40, 80), y + rng.uniform(-3, 3))], w=0.5, wobble=0.5)
    # the cot: frame legs and rails, far rail up and right, a folded blanket on the mattress
    pen.line([A(COT_L, RAIL), A(COT_R, RAIL)], w=1.8, wobble=0.4, overshoot=2)
    pen.line(catmull([A(COT_L, RAIL - 18), A(COT_L + 120, RAIL - 15), A(COT_R, RAIL - 18)], False, 10), w=1.5, wobble=0.4, overshoot=2)
    pen.line([A(COT_L, RAIL - 18), A(COT_L - 2, RAIL)], w=1.4, wobble=0.3)
    pen.line([A(COT_R, RAIL - 18), A(COT_R + 2, RAIL)], w=1.4, wobble=0.3)
    pen.line([A(COT_L, RAIL - 18), A(COT_L + 24, RAIL - 32), A(COT_L + 70, RAIL - 30)], w=1.0, wobble=0.3)   # the pillow end, raised
    pen.line([A(COT_L, RAIL) + OFF, A(COT_R, RAIL) + OFF], w=1.0, wobble=0.4)
    for x in (COT_L + 6, COT_R - 6):
        pen.line([A(x, RAIL), A(x - 1, FLOOR)], w=1.8, wobble=0.3)
        pen.line([A(x, RAIL) + OFF, A(x, FLOOR) + OFF * 0.9], w=0.9, wobble=0.3)
    pen.line([A(COT_L + 6, 436), A(COT_R - 6, 436)], w=1.0, wobble=0.5)
    for k in range(5):
        x = COT_L + 14 + k * 24
        pen.line([A(x, RAIL - 9), A(x + 14, RAIL - 4), A(x + 30, RAIL - 9)], w=0.6, wobble=0.3)   # the blanket's folds
    pen.line(catmull([A(COT_L + 160, RAIL - 12), A(COT_L + 200, RAIL - 22), A(COT_R - 20, RAIL - 18)], False, 8), w=1.0, wobble=0.3)
    for k in range(5):                                                 # the shadow under the cot
        pen.line([A(COT_L + 10 + k * 8, 440 + k * 2), A(COT_R + 12 - k * 20, 441 + k * 2)], w=0.5, wobble=0.5)
    # the cup: a rim ring, a handle, and its shadow
    pen.line([A(353, FLOOR - 44), A(372, FLOOR - 38), A(391, FLOOR - 44)], w=0.8, wobble=0.15)
    pen.line(catmull([A(391, FLOOR - 36), A(410, FLOOR - 36), A(410, FLOOR - 16), A(386, FLOOR - 14)], False, 6), w=1.3, wobble=0.15)
    pen.line([A(380, FLOOR + 3), A(424, FLOOR + 4)], w=0.6, wobble=0.4)
    # the marks over the cot: groups of five and a short last group
    def group(x, y, n):
        for k in range(min(n, 4)):
            pen.stroke(np.array([A(x + k * 7, y), A(x + k * 7 + rng.uniform(-1, 1), y + 30 + rng.uniform(-2, 2))]), 0.9, taper=(0.1, 0.2), wobble=0.2)
        if n == 5:
            pen.stroke(np.array([A(x - 5, y + 24), A(x + 29, y + 6)]), 0.9, taper=(0.1, 0.2), wobble=0.2)
    group(90, 238, 5); group(138, 240, 5); group(186, 238, 5); group(100, 286, 5); group(148, 288, 2)
    # the sign over the door: a ring, a bar through it, three dots
    cx, cy = (DOOR_L + DOOR_R) / 2, LINTEL - 14
    pen.ellipse(A(cx, cy), 11, 10.5, w=1.5, turns=1.05, wobble=0.2)
    pen.line([A(cx - 19, cy + 3), A(cx + 19, cy - 3)], w=1.5, wobble=0.15)
    for k in (-1, 0, 1):
        pen.stroke(np.array([A(cx + k * 8 - 1, cy - 24), A(cx + k * 8 + 1, cy - 20)]), 1.2, taper=(0.3, 0.3))
    for k in range(10):                                                # grit along the foot of the wall
        x = rng.uniform(X0 + 20, X1 - 20)
        pen.line([A(x, FLOOR + rng.uniform(2, 8)), A(x + rng.uniform(4, 9), FLOOR + rng.uniform(2, 8))], w=0.5, wobble=0.3)


def s_sign(pen):
    """The sign over the door, copied larger."""
    pen.ellipse(A(70, 70), 24, 22, w=1.5, turns=1.05, wobble=0.25)
    pen.line([A(30, 76), A(112, 64)], w=1.5, wobble=0.2)
    for k in (-1, 0, 1):
        pen.stroke(np.array([A(70 + k * 18 - 2, 22), A(70 + k * 18 + 2, 30)]), 1.4, taper=(0.3, 0.3))
    pen.line([(20, 118), (120, 118)], w=0.6, wobble=0.5)


def s_cup(pen):
    """The cup from above and in section."""
    hand_ellipse(pen, (50, 50), 30, 12, 0, w=1.1, passes=2)
    hand_ellipse(pen, (50, 50), 22, 8, 0, w=0.8, passes=1)
    pen.line([(20, 110), (26, 160), (74, 160), (80, 110)], w=1.2, wobble=0.3, passes=2, spread=0.5)
    pen.line([(20, 110), (80, 110)], w=1.0, wobble=0.3)
    for k in range(4):
        pen.stroke(np.array([(28 + k * 12, 120), (24 + k * 12, 152)]), 0.5, taper=(0.2, 0.2), wobble=0.2)


def first_try(pen):
    pen.line([(20, 100), (110, 100), (110, 40), (20, 40), (20, 100)], w=0.9, wobble=0.6)
    pen.line([(44, 100), (44, 60), (84, 60), (84, 100)], w=0.8, wobble=0.5)
    pen.line([(30, 120), (140, 120)], w=0.8)


L.page(pen, {"sign": (s_sign, (14, 14, 126, 124)), "cup": (s_cup, (14, 30, 86, 166))},
       crossed_draw=(first_try, (14, 34, 144, 126)))
save(pen, os.environ.get("OUT", "entry_chamber"))
