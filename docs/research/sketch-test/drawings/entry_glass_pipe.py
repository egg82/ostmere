"""Journal entry `glass_pipe` (places): a run of thick glass pipe coming out of a rock face, broken off at its near end,
the bore open and dark. Run: bash render.sh entry_glass_pipe -> entry_glass_pipe_ink.png

A place with one object in it, so no animal to measure: the pipe is as thick as a man's thigh (outer diameter D ~0.35 m),
the wall ~0.14 D, the bore ~0.72 D. Seen from a little above and to one side, so its far end runs back into the rock
and its broken end faces the viewer as a ring: a circle on the broken face draws as an ellipse 0.55 as wide as it is
tall. The break is jagged, not square. Glass is drawn with long smooth contours, few hatch strokes and two bright
streaks left white along the lit side; the rock is hatched and broken-edged, and a few lines of rising air stand
above the pipe where it is warm.
"""
import os
from journal import *

SEED = int(os.environ.get("SEED", 43))
pen = JournalPen(SEED)
L = Layout(int(os.environ.get("LAYOUT_SEED", 75)), "entries/entry_glass_pipe", text_scale=1.3)
A = lambda *p: np.array(p, float)
rng = np.random.default_rng(SEED)

D = 120
"""The pipe's outer diameter, in drawing px."""
FACE = A(190, 340)
"""The centre of the broken end."""
FAR = A(520, 292)
"""Where the pipe goes into the rock: the centre of the circle there."""
W_FACE, H_FACE = 0.55 * D / 2, D / 2

body = [FACE + (0, -H_FACE), A(360, 330) , FAR + (0, -D * 0.46), FAR + (0, D * 0.46), A(360, 440) , FACE + (0, H_FACE)]
pipe = mk("pipe", [tube([FACE + (8, 0), (330, 336), (440, 316), FAR + (4, 0)], [D, D * 0.98, D * 0.94, D * 0.9]),
                   ell_poly(FACE, W_FACE, H_FACE, 0)], 6, z=3, tone=-0.2, lw=1.9, hatch_angle=-50, hatch_spacing=6.0)
rock = mk("rock", [catmull([A(430, 130), A(510, 100), A(556, 112), A(560, 516), A(470, 540), A(430, 470), A(452, 400),
                            A(430, 330), A(452, 250), A(424, 190)], True, 10)], 8, z=4, tone=0.45, lw=1.8,
          hatch_angle=62, hatch_spacing=3.6)
ground = mk("ground", [catmull([A(40, 470), A(180, 454), A(340, 462), A(470, 456), A(560, 470), A(560, 500), A(300, 512), A(40, 500)],
                               True, 10)], 6, z=0, tone=0.55, lw=1.0, hatch_angle=14, hatch_spacing=3.4)
parts = [ground, rock, pipe]

with L.figure(pen, (320, 320)):
    with pen.construction():
        pen.line([FACE, FAR], w=0.5, wobble=0.8, overshoot=10)                  # the pipe's axis
        hand_ellipse(pen, FACE, W_FACE, H_FACE, 0)
        hand_ellipse(pen, FAR, W_FACE * 0.9, H_FACE * 0.9, 0)
        pen.line([(60, 470), (580, 474)], w=0.45, wobble=0.6)
    ink_figure(pen, parts, SEED, hatch_t=0.55, part_t={"pipe": 0.78, "rock": 0.42, "ground": 0.3},
               cross={"rock": (0.8, -25)})
    # the broken end: the bore dark, the wall a ring, the break a ragged line
    bore = [FACE + (np.cos(t) * W_FACE * 0.74, np.sin(t) * H_FACE * 0.74) for t in np.linspace(0, 2 * np.pi, 28, endpoint=False)]
    pen.fill(np.array(bore))
    pen.line(bore + [bore[0]], w=1.3, wobble=0.25)
    for k in range(9):                                                          # chips along the broken edge
        t = np.radians(100 + k * 18)
        p = FACE + (np.cos(t) * W_FACE, np.sin(t) * H_FACE)
        pen.stroke(np.array([p, p + (np.cos(t) * 7 + rng.normal(0, 2), np.sin(t) * 5)]), 0.9, taper=(0.1, 0.8), wobble=0.2)
    # the glass: two bright streaks left clean by short strokes either side of them, and the wall's thickness shown
    for y0, dy in ((-34, 0), (-20, 1)):
        a = FACE + (46, y0)
        pen.stroke(np.array([a + (0, 0), a + (96, 4 + dy), a + (170, 4 + dy)]), 0.5, taper=(0.4, 0.4), wobble=0.2)
    for x in (270, 330, 400):                                                   # a faint seam where the glass was joined
        pen.line([(x, 276 + (x - 270) * -0.12), (x + 2, 340 + (x - 270) * -0.09), (x, 396 + (x - 270) * -0.1)], w=0.5, wobble=0.3)
    for k in range(5):                                                          # the air rising where it is warm
        x0 = 220 + k * 48
        ys = np.linspace(262 - k * 3, 190 - rng.uniform(0, 26), 14)
        pen.line([(x0 + 4 * np.sin(y / 8 + k), y) for y in ys], w=0.5, wobble=0.4)
    for k in range(10):                                                         # splinters of glass on the ground
        q = A(120 + rng.uniform(0, 140), 466 + rng.uniform(0, 26))
        pen.line([q, q + (rng.uniform(4, 9), rng.uniform(-3, 2)), q + (rng.uniform(1, 4), rng.uniform(3, 6)), q], w=0.8, wobble=0.1)
    for y in (180, 240, 400, 470):                                              # cracks in the rock face
        pen.line([(440 + rng.uniform(0, 20), y), (480, y + rng.uniform(-12, 12)), (540, y + rng.uniform(-18, 18))],
                 w=0.8, wobble=0.5)


def s_end(pen):
    """The broken end square on: the ring of the wall, the bore, the break's teeth."""
    ring = [A(70, 80) + (np.cos(t) * 56, np.sin(t) * 56) for t in np.linspace(0, 2 * np.pi, 40)]
    bore = [A(70, 80) + (np.cos(t) * 40, np.sin(t) * 40) for t in np.linspace(0, 2 * np.pi, 32)]
    pen.line(ring, w=1.3, passes=2, spread=0.6)
    pen.line(bore, w=1.1, passes=2, spread=0.5)
    for k in range(10):
        t = np.radians(k * 36 + 8)
        p = A(70, 80) + (np.cos(t) * 56, np.sin(t) * 56)
        pen.stroke(np.array([p, p + (np.cos(t) * 8, np.sin(t) * 8)]), 0.8, taper=(0.1, 0.8), wobble=0.2)
    pen.line([(70, 80), (126, 80)], w=0.6, wobble=0.2)
    pen.arrow(A(70, 80), A(126, 80), bend=0, w=0.7, head=5)


def s_section(pen):
    """A length of the wall in section: two thick lines, the gap between them, the bore."""
    pen.line([(20, 34), (160, 30)], w=1.3, wobble=0.3)
    pen.line([(20, 52), (160, 48)], w=1.1, wobble=0.3)
    pen.line([(20, 110), (160, 108)], w=1.1, wobble=0.3)
    pen.line([(20, 128), (160, 126)], w=1.3, wobble=0.3)
    for x in range(28, 160, 9):                                           # the glass, a few strokes across each wall
        for y0 in (34, 110):
            pen.stroke(np.array([(x, y0 + 4), (x + 5, y0 + 16)]), 0.5, taper=(0.2, 0.2), wobble=0.1)
    pen.line([(12, 30), (12, 52)], w=0.7)
    pen.line([(8, 30), (16, 30)], w=0.7); pen.line([(8, 52), (16, 52)], w=0.7)


def first_try(pen):
    hand_ellipse(pen, (80, 74), 52, 26, 0, w=0.9, passes=2)
    pen.line([(80, 48), (170, 40)], w=0.8)
    pen.line([(80, 100), (170, 108)], w=0.8)


L.page(pen, {"end": (s_end, (6, 18, 136, 144)), "section": (s_section, (4, 24, 166, 134))},
       crossed_draw=(first_try, (20, 36, 180, 114)))
save(pen, os.environ.get("OUT", "entry_glass_pipe"))
