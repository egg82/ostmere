"""Journal entry `crawler`: a pale blind many-legged grazer the size of a cat, side on, head low. Run:
bash render.sh entry_crawler -> entry_crawler_ink.png

Measured off a ground beetle and a large woodlouse, body length B from the head's front to the shell's rear: shell ~0.85 B,
low and domed, height ~0.3 B, built of four overlapping plates with the rear one the smallest; head ~0.2 B, small, flat
in front and eyeless, with two feelers ~0.9 B that sweep forward and down and are held out ahead like a blind man's
hands. Six legs in three pairs, each in three joints with the knee higher than the back of the shell's edge, the foot
a short hooked point; the rear pair angles back. Pale, so the shading stays light: the hand bothered only along the
shell's far edge and under the body.
"""
import os
from journal import *

SEED = int(os.environ.get("SEED", 29))
pen = JournalPen(SEED)
L = Layout(int(os.environ.get("LAYOUT_SEED", 53)), "entries/entry_crawler", text_scale=1.3)
A = lambda *p: np.array(p, float)

GROUND = 474
HEAD = (A(166, 372), 30, 25, 8)
HIPS = [A(244, 384), A(306, 390), A(372, 386)]
LEGS = [[HIPS[0], A(196, 404), A(184, GROUND - 2)],
        [HIPS[1], A(334, 412), A(336, GROUND - 2)],
        [HIPS[2], A(452, 402), A(466, GROUND - 2)]]
FAR_LEGS = [[HIPS[0] + (22, -4), A(246, 398), A(232, GROUND - 6)],
            [HIPS[1] + (22, -4), A(372, 406), A(376, GROUND - 6)],
            [HIPS[2] + (20, -4), A(492, 396), A(504, GROUND - 6)]]
PLATES = [(A(238, 340), 62, 52, -6), (A(300, 330), 66, 56, -2), (A(362, 338), 62, 52, 4), (A(414, 358), 40, 36, 12)]
FEELERS = [[A(142, 362), A(106, 344), A(66, 352), A(38, 382), A(30, 420)],
           [A(146, 372), A(110, 368), A(76, 384), A(56, 414), A(54, 440)]]

shell = mk("shell", [ell_poly(*p) for p in PLATES] + [tube([(236, 360), (310, 364), (390, 366)], [50, 54, 46])], 14,
           z=3, tone=-0.05, lw=1.9, hatch_angle=-35, hatch_spacing=3.6)
head = mk("head", [ell_poly(*HEAD), tube([(186, 364), (206, 362), (222, 358)], [34, 38, 40])], 8, z=3.2, tone=-0.05)
near = [mk(f"near{i}", limb(c, [13, 9, 5], knuckles=[(1, 5)]), 3, z=2.9, tone=-0.05, lw=1.5) for i, c in enumerate(LEGS)]
far = [mk(f"far{i}", limb(c, [11, 8, 4]), 3, z=1, tone=0.35, lw=1.3) for i, c in enumerate(FAR_LEGS)]
parts = [ground_shadow(150, 500, GROUND + 6, 8), *far, shell, head, *near]

with L.figure(pen, (270, 390)):
    with pen.construction():
        pen.line([(150, 384), (230, 320), (310, 310), (400, 334), (470, 388)], w=0.5, wobble=1.0, overshoot=10)
        pen.line([(26, GROUND + 4), (520, GROUND - 2)], w=0.45, wobble=0.6)
        for c in PLATES + [HEAD]:
            hand_ellipse(pen, *c)
        for c in LEGS:
            bones(pen, c)
    ink_figure(pen, parts, SEED, hatch_t=0.66, form_parts=("shell",), part_t={"shell": 0.55, **{f"near{i}": 0.6 for i in range(3)}},
               cross={f"far{i}": (0.9, 25) for i in range(3)})
    for i in range(3):                                                    # the plates' seams, where each rides over the next
        a = PLATES[i][0] + (PLATES[i][1] - 6, 0)
        pen.line([a + (0, -50 + i * 4), a + (4, -20), a + (3, 14), a + (-2, 40)], w=1.1, wobble=0.5)
    pen.line([(200, 322), (260, 292), (330, 290), (396, 312), (432, 342)], w=0.7, wobble=0.5)    # the ridge along the back
    for q in LEGS:                                                        # a hooked point at each foot
        f = q[-1]
        pen.stroke(np.array([f + (-5, -10), f + (0, 1), f + (6, -2)]), 1.0, taper=(0.1, 0.8), wobble=0.1)
    for k, f in enumerate(FEELERS):                                       # the feelers, held out ahead, ringed
        c = catmull(f, False, 10)
        pen.line(c, w=1.2 - 0.2 * k, wobble=0.3, passes=2, spread=0.4)
        for i in range(3, len(c) - 1, 4):
            n = normals(c)[i]
            pen.stroke(np.array([c[i] - n * 2.2, c[i] + n * 2.2]), 0.5, taper=(0.2, 0.2))
    pen.line([(150, 358), (146, 368), (148, 380)], w=0.8)                 # the flat front of the head, no eye
    for d in (-5, 3):
        pen.stroke(np.array([(152, 386 + d), (146, 394 + d), (150, 400 + d)]), 0.8, taper=(0.2, 0.5), wobble=0.1)   # mouthparts
    for d in (0, 1):
        pen.stroke(np.array([(176 + 6 * d, 354), (178 + 6 * d, 360)]), 0.6, taper=(0.3, 0.3))   # two pits where eyes would be


def s_feeler(pen):
    """A feeler's tip, ringed, with the fine hairs it carries."""
    c = catmull([A(20, 120), A(70, 96), A(124, 90), A(176, 106)], False, 14)
    pen.line(c, w=1.4, wobble=0.25, passes=2, spread=0.5)
    nr = normals(c)
    for i in range(2, len(c) - 1, 3):
        pen.stroke(np.array([c[i] - nr[i] * 4, c[i] + nr[i] * 4]), 0.6, taper=(0.2, 0.2))
    for i in range(len(c) - 14, len(c) - 1, 2):
        for k in (-1, 1):
            pen.stroke(np.array([c[i], c[i] + nr[i] * k * 9 + (6, 2)]), 0.5, taper=(0.1, 0.5), wobble=0.1)


def s_foot(pen):
    """The foot: the shin ending in a hook, three spines along the last joint."""
    pen.line([(40, 40), (74, 40), (96, 86), (100, 126), (92, 140), (86, 126), (82, 94), (62, 56), (40, 56), (40, 40)],
             w=1.2, passes=2, spread=0.5)
    for y in (70, 90, 110):
        pen.stroke(np.array([(96, y), (112, y - 6), (120, y - 2)]), 0.8, taper=(0.1, 0.7), wobble=0.1)
    pen.stroke(np.array([(92, 138), (100, 156), (84, 160)]), 1.1, taper=(0.1, 0.8), wobble=0.1)


def first_try(pen):
    hand_ellipse(pen, (84, 78), 56, 28, 0, w=0.9, passes=2)
    hand_ellipse(pen, (30, 74), 16, 14, 0, w=0.8, passes=1)
    pen.ellipse(A(26, 70), 3, 3, rot=0, w=1.0, turns=1.0, wobble=0.1)
    for x in (56, 84, 112):
        pen.line([(x, 104), (x - 8, 130)], w=0.8)


L.page(pen, {"feeler": (s_feeler, (14, 80, 180, 130)), "foot": (s_foot, (30, 34, 126, 166))},
       crossed_draw=(first_try, (6, 40, 160, 136)))
save(pen, os.environ.get("OUT", "entry_crawler"))
