"""Journal entry `wasp`. Run: bash render.sh entry_wasp -> entry_wasp_ink.png

Measured off a paper wasp, side on, length from head to the abdomen's tip B (here 330): head ~0.13 B across, thorax ~0.2 B long and
nearly round, the waist a stalk ~0.12 B long and a third as thick, the abdomen ~0.33 B long and tapering to a point, held a little
above the line of the back; wings ~0.7 B long, narrow, swept back over the abdomen; legs ~0.35 B, thin, bent at the knee, the hind pair trailing;
antennae ~0.25 B, bent at the middle.
Description and the words on the page: content/team/week-eight/sketches/.
"""
import os
from journal import *

SEED = int(os.environ.get("SEED", 64))
pen = JournalPen(SEED)
L = Layout(int(os.environ.get("LAYOUT_SEED", 3)), "../../../../content/team/week-eight/sketches/wasp", text_scale=1.3)
A = lambda *p: np.array(p, float)
rng = np.random.default_rng(SEED)

TABLE = 376
HEAD = (A(168, 262), 22, 19, -10)
THORAX = (A(230, 250), 40, 34, -15)
GASTER = (A(400, 272), 74, 30, 12)
WAIST = [A(262, 256), A(300, 260), A(330, 266)]
LEGS = [[A(214, 280), A(172, 312), A(168, TABLE - 4)], [A(234, 288), A(224, 336), A(240, TABLE - 2)],
        [A(252, 286), A(300, 322), A(334, TABLE - 4)]]
FAR = [[A(224, 284), A(196, 326), A(200, TABLE - 8)], [A(246, 288), A(274, 330), A(296, TABLE - 8)]]
WING = [(A(300, 200), 92, 17, -20), (A(310, 214), 84, 14, -10)]

body = mk("body", [ell_poly(*HEAD), ell_poly(*THORAX), tube(WAIST, [11, 9, 11]), ell_poly(*GASTER)], 3, z=4, tone=0.55, lw=1.8,
          hatch_angle=60, hatch_spacing=3.0)
legs = [mk(f"leg{i}", [tube(c, [8, 6, 4])], 1, z=3, tone=0.25, lw=1.3) for i, c in enumerate(LEGS)]
far = [mk(f"far{i}", [tube(c, [7, 5, 3])], 1, z=2, tone=0.5, lw=1.0) for i, c in enumerate(FAR)]
wings = [mk(f"wing{i}", [ell_poly(*w)], 2, z=5 + i, tone=0.0, lw=1.2) for i, w in enumerate(WING)]
table = Part("table", [A(20, TABLE), A(580, TABLE - 2), A(580, TABLE + 52), A(20, TABLE + 52)], z=1, tone=0.35, lw=1.6, n=2, smooth_contour=False)
table.hatch_angle, table.hatch_spacing = -3, 4.0
parts = [table, *far, *legs, body, *wings]

with L.figure(pen, (300, 320)):
    with pen.construction():
        pen.line([(150, 262), (430, 276)], w=0.45, wobble=0.5, overshoot=10)
        pen.line([(30, TABLE), (570, TABLE - 2)], w=0.45, wobble=0.6, overshoot=6)
        for c, rx, ry, rot in (HEAD, THORAX, GASTER, *WING):
            hand_ellipse(pen, c, rx, ry, rot)
        for c in LEGS:
            bones(pen, c)
    ink_figure(pen, parts, SEED, hatch_t=0.6, part_t={"body": 0.55, "table": 0.45, "wing0": 0.0, "wing1": 0.0},
               cross={"body": (0.9, -50)})
    # the wings are outlined only, a few veins down their length
    for i, w in enumerate(WING):
        c, rx, ry, rot = w
        a = np.radians(rot)
        d = np.array([np.cos(a), np.sin(a)])
        n_ = np.array([-d[1], d[0]])
        for k, f in enumerate((-0.5, 0.0, 0.45)):
            pen.line([c - d * rx * 0.85 + n_ * ry * f * 0.8, c + d * rx * 0.3 + n_ * ry * f * 0.5, c + d * rx * 0.8 + n_ * ry * f * 0.15],
                     w=0.5, wobble=0.2)
    # the face: eye, mandibles gripping a scrap, antennae
    pen.fill(catmull([A(164, 255), A(170, 251), A(176, 256), A(170, 261)], True, 5))
    pen.line([A(148, 266), A(138, 272), A(146, 280)], w=1.0, wobble=0.15)
    pen.line([A(150, 270), A(142, 262)], w=0.8, wobble=0.15)
    for s, tip in ((0, (118, 214)), (1, (136, 200))):
        pen.line([A(156 + s * 6, 246), A(142 + s * 5, 224), A(*tip)], w=0.9, wobble=0.2)
        pen.ellipse(A(*tip), 2.4, 2.4, w=0.6, turns=1.0, wobble=0.1)
    scrap = [A(118, 268), A(142, 258), A(150, 296), A(124, 304), A(112, 288)]            # a scrap of paper, torn at one side
    pen.line(scrap + [scrap[0]], w=1.1, wobble=0.4, passes=2, spread=0.5)
    for k in range(3):
        pen.line([A(122 + k * 2, 272 + k * 8), A(142 + k * 2, 266 + k * 8)], w=0.5, wobble=0.4)
    # banding on the abdomen, the sting's point, hair on the thorax
    for x in (344, 372, 398, 424):
        pen.line([A(x, 246 + (x - 344) * 0.1), A(x + 4, 292 + (x - 344) * 0.08)], w=1.0, wobble=0.25)
    pen.line([A(452, 278), A(474, 284)], w=0.9, wobble=0.2)
    tufts(pen, [A(220 + k * 8, 232 + abs(k - 2) * 2) for k in range(5)], (0.1, -1), length=(5, 9), w=0.5)
    # the legs' joints and the feet gripping the grain
    for c in LEGS + FAR:
        for q in (c[1],):
            pen.ellipse(q, 2.2, 2.2, w=0.6, turns=1.0, wobble=0.1)
        pen.line([c[2] + (-7, 1), c[2], c[2] + (7, 2)], w=0.8, wobble=0.15)
    for k in range(7):
        y = TABLE + 6 + k * 6
        x0 = rng.uniform(40, 140)
        pen.line([(x0, y), (x0 + rng.uniform(120, 340), y + rng.uniform(-1, 1))], w=0.5, wobble=0.5)
    pen.line([(40, TABLE + 52), (560, TABLE + 52)], w=1.2, wobble=0.6)


def s_head(pen):
    """The head from the front: two eyes, a pale face, the jaws open."""
    hand_ellipse(pen, (70, 74), 36, 40, 0, w=1.1, passes=2)
    for dx in (-17, 17):
        pen.fill(catmull([A(70 + dx - 6, 62), A(70 + dx, 55), A(70 + dx + 6, 62), A(70 + dx, 72)], True, 6))
    pen.line([A(50, 94), A(60, 106), A(70, 98), A(80, 106), A(90, 94)], w=1.1, wobble=0.15)
    for s in (-1, 1):
        pen.line([A(70 + s * 8, 40), A(70 + s * 22, 14), A(70 + s * 38, 8)], w=0.9, wobble=0.2)


def s_wing(pen):
    """One wing laid flat, its veins."""
    pen.line([A(16, 100), A(60, 70), A(120, 54), A(138, 62), A(90, 98), A(30, 112), A(16, 100)], w=1.0, wobble=0.2, passes=2, spread=0.5)
    pen.line([A(18, 100), A(70, 74), A(130, 58)], w=0.8, wobble=0.15)
    for k in range(4):
        pen.line([A(40 + k * 22, 90 - k * 8), A(52 + k * 22, 106 - k * 6)], w=0.5, wobble=0.15)


def first_try(pen):
    hand_ellipse(pen, (60, 80), 40, 16, 0, w=0.9, passes=2)
    hand_ellipse(pen, (110, 84), 22, 14, 0, w=0.9, passes=1)
    pen.line([(40, 96), (30, 130)], w=0.8, wobble=0.3)


L.page(pen, {"head": (s_head, (24, 4, 118, 112)), "wing": (s_wing, (10, 48, 144, 116))},
       crossed_draw=(first_try, (14, 50, 134, 134)))
save(pen, os.environ.get("OUT", "entry_wasp"))
