"""Journal entry `keeper`: a tall figure built of dressed stone with bone at every joint and a lantern for a head,
standing square to the viewer, one hand holding a slate. Run: bash render.sh entry_keeper -> entry_keeper_ink.png

Proportioned off a standing man, height H from the soles to the top of the head: here ~1.25 times a man's, head ~0.16 H
(a box with a pitched cap and a ring on top, the glass on its front), neck a single short bone, shoulders ~0.33 H across,
torso ~0.28 H, thighs and shins ~0.2 H each, arms reaching to mid-thigh. Every limb is a block ~0.4 as wide as it is
long, squared at the corners and never rounded; each joint is a bone knuckle ~0.5 of the block's width, lighter than the
stone. The stone is drawn with its courses, two or three per block. The slate is a flat block held up at the chest.
"""
import os
from journal import *

SEED = int(os.environ.get("SEED", 37))
pen = JournalPen(SEED)
L = Layout(int(os.environ.get("LAYOUT_SEED", 66)), "entries/entry_keeper", text_scale=1.3)
A = lambda *p: np.array(p, float)
rng = np.random.default_rng(SEED)

GROUND = 520


def blk(cx, cy, w, h, rot=0.0):
    """A dressed block: a rectangle with its corners a pixel or two off true, turned by rot degrees."""
    pts = np.array([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]) + rng.normal(0, 1.3, (4, 2))
    a = np.radians(rot)
    R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    return pts @ R.T + (cx, cy)


def stone(name, c, w, h, rot=0.0, z=2, tone=0.15):
    """A limb or trunk of two courses of dressed stone, the upper one set a little off the lower."""
    cx, cy = c
    return mk(name, [blk(cx + rng.uniform(-2.5, 2.5), cy - h / 4, w, h / 2, rot + rng.uniform(-3, 3)),
                     blk(cx + rng.uniform(-2.5, 2.5), cy + h / 4, w * rng.uniform(0.9, 1.0), h / 2, rot + rng.uniform(-3, 3))],
              2, z=z, tone=tone, lw=1.8, hatch_angle=-40, hatch_spacing=3.6)


def bone(name, c, rx=14, ry=11, z=3):
    return mk(name, [ell_poly(A(*c), rx, ry, 0), ell_poly(A(c[0] - rx * 0.7, c[1] + 1), rx * 0.45, ry * 0.8, 0),
                     ell_poly(A(c[0] + rx * 0.7, c[1] + 1), rx * 0.45, ry * 0.8, 0)], 3, z=z, tone=-0.35, lw=1.4)


HEAD_BOX, CAP = (304, 126), [(270, 98), (338, 100), (324, 68), (284, 66)]
parts = [
    ground_shadow(200, 410, GROUND + 4, 9),
    stone("foot_l", (258, 512), 46, 16, 0, z=2), stone("foot_r", (346, 512), 46, 16, 0, z=2),
    stone("shin_l", (262, 464), 28, 84, 1), stone("shin_r", (342, 464), 28, 84, -1),
    stone("thigh_l", (270, 382), 32, 90, 2), stone("thigh_r", (336, 382), 32, 90, -2),
    stone("pelvis", (302, 316), 66, 34, 0, z=2.5), stone("torso", (302, 244), 74, 112, 0, z=2.5),
    stone("arm_l", (250, 258), 22, 100, 2), stone("fore_l", (244, 366), 20, 96, 1), stone("hand_l", (242, 432), 22, 28, 0),
    stone("arm_r", (356, 256), 22, 100, -3), stone("fore_r", (366, 362), 20, 90, -8), stone("hand_r", (374, 424), 22, 26, -8, z=3.4),
    stone("slate", (400, 366), 44, 62, 5, z=3.2, tone=0.5),
    mk("head", [blk(*HEAD_BOX, 48, 56, 5)], 2, z=3, tone=0.15, lw=1.8),
    mk("cap", [np.array(CAP, float)], 2, z=3, tone=0.2, lw=1.7, hatch_angle=60, hatch_spacing=3.2),
    bone("neck", (300, 170), 14, 12), bone("hip_l", (276, 340), 12, 10), bone("hip_r", (330, 340), 12, 10),
    bone("knee_l", (264, 424), 14, 11), bone("knee_r", (340, 424), 14, 11), bone("sh_l", (258, 200), 14, 12), bone("sh_r", (348, 200), 14, 12),
    bone("el_l", (248, 312), 11, 9), bone("el_r", (360, 308), 11, 9), bone("wr_l", (243, 414), 9, 7), bone("wr_r", (372, 406), 9, 7, z=3.3),
]

with L.figure(pen, (300, 300)):
    with pen.construction():
        pen.line([(300, 50), (300, GROUND + 4)], w=0.45, wobble=0.5, overshoot=8)             # the figure's upright
        pen.line([(150, GROUND + 4), (460, GROUND)], w=0.45, wobble=0.6)
        pen.line([(244, 200), (360, 200)], w=0.4, wobble=0.5, overshoot=6)                     # the shoulder line
        for c, rx, ry in (((302, 244), 40, 60), ((304, 126), 28, 30)):
            hand_ellipse(pen, A(*c), rx, ry, 0)
    ink_figure(pen, parts, SEED, hatch_t=0.6, part_t={"torso": 0.45, "pelvis": 0.45, "thigh_l": 0.52, "thigh_r": 0.52, "slate": 0.5},
               cross={"torso": (0.9, 30)})
    for y in (216, 244, 270):                                                                 # the torso's courses
        pen.line([(266, y + rng.normal(0, 1)), (302, y + 2), (338, y + rng.normal(0, 1))], w=0.8, wobble=0.35)
    for x, y0 in ((290, 216), (318, 244), (296, 270)):
        pen.line([(x, y0), (x + 1, y0 + 26)], w=0.7, wobble=0.3)
    for c in ((270, 382), (336, 382)):
        for dy in (-20, 0):
            pen.line([(c[0] - 16, c[1] + dy), (c[0], c[1] + dy + 2), (c[0] + 16, c[1] + dy)], w=0.7, wobble=0.3)
    for c in ((262, 464), (342, 464)):
        pen.line([(c[0] - 14, c[1] - 14), (c[0] + 14, c[1] - 12)], w=0.7, wobble=0.3)
    # the lantern: a window on the front, a flame behind it, the ring on top
    pen.line([(286, 108), (324, 110), (326, 146), (288, 144), (286, 108)], w=1.2, wobble=0.25)
    pen.line([(305, 109), (307, 145)], w=0.8, wobble=0.2)
    pen.line([(287, 127), (325, 128)], w=0.8, wobble=0.2)
    pen.fill(catmull([A(305, 140), A(299, 132), A(303, 122), A(306, 116), A(310, 124), A(312, 134)], True, 6))
    for k in range(7):                                                                         # the light, thrown out
        a = np.radians(-80 + k * 27)
        d = A(np.cos(a), np.sin(a))
        pen.stroke(np.array([A(306, 128) + d * 36, A(306, 128) + d * (48 + rng.uniform(0, 8))]), 0.55, taper=(0.1, 0.6), wobble=0.2)
    pen.ellipse(A(304, 58), 9, 7, rot=0, w=1.4, turns=1.05, wobble=0.3)
    pen.line([(296, 68), (304, 64), (312, 68)], w=1.0)
    # the slate: a frame, and rows of short strokes crossed in fives
    pen.line([(380, 338), (422, 342), (422, 394), (380, 392), (380, 338)], w=1.0, wobble=0.3)
    for r in range(4):
        for k in range(4):
            x = 388 + k * 8 + rng.normal(0, 0.5)
            y = 350 + r * 11
            pen.stroke(np.array([(x, y), (x + 0.5, y + 7)]), 0.7, taper=(0.1, 0.2), wobble=0.1)
        pen.stroke(np.array([(386, y + 7), (416, y + 1)]), 0.6, taper=(0.1, 0.2), wobble=0.1)


def s_joint(pen):
    """A joint from the front: two block ends and the bone between them, pale and knuckled, a pin through it."""
    pen.line([(30, 20), (110, 20), (110, 62), (30, 62), (30, 20)], w=1.2, wobble=0.3)
    pen.line([(30, 118), (110, 118), (110, 160), (30, 160), (30, 118)], w=1.2, wobble=0.3)
    for c, rx, ry in (((54, 90), 14, 17), ((86, 90), 14, 17), ((70, 90), 22, 22)):
        hand_ellipse(pen, A(*c), rx, ry, 0, w=1.0, passes=1)
    pen.line([(70, 70), (70, 110)], w=0.7, wobble=0.2)
    pen.line([(40, 30), (100, 31)], w=0.6, wobble=0.3)
    pen.line([(40, 142), (100, 144)], w=0.6, wobble=0.3)


def s_slate(pen):
    """The slate laid flat: a thin block, a bevelled edge, the strokes in rows."""
    pen.line([(20, 30), (130, 24), (136, 120), (26, 128), (20, 30)], w=1.3, wobble=0.3)
    pen.line([(26, 128), (28, 136), (138, 128), (136, 120)], w=0.9, wobble=0.3)
    for r in range(5):
        for k in range(6):
            x = 36 + k * 14
            y = 44 + r * 15
            pen.stroke(np.array([(x, y), (x + 1, y + 10)]), 0.8, taper=(0.1, 0.2), wobble=0.1)
        pen.stroke(np.array([(32, y + 10), (110, y + 2)]), 0.7, taper=(0.1, 0.2), wobble=0.1)


def first_try(pen):
    hand_ellipse(pen, (80, 40), 24, 26, 0, w=0.9, passes=2)
    for x in (62, 98):
        pen.line([(x, 66), (x, 120)], w=0.8)
    hand_ellipse(pen, (80, 124), 30, 8, 0, w=0.8, passes=1)


L.page(pen, {"joint": (s_joint, (20, 14, 120, 166)), "slate": (s_slate, (16, 20, 142, 140))},
       crossed_draw=(first_try, (40, 8, 124, 140)))
save(pen, os.environ.get("OUT", "entry_keeper"))
