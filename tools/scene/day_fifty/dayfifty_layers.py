"""Day fifty's layers (app/ashfall_app/rules/days/week_eight/day_fifty.toml), in the groups build.py splices into its draw
order: from V1 (`drift_three`) the far hill's column back, bent by the wind, where the Still's lid was, and the Still's
fog and lid ended; from V2 (`snares_torn`) the four snares gone, each laid again at its stage of `snare_line`, the last
one last; n43 crouched at the last snare while A53 (`walk_the_line`) runs (`snares:margaret`), and by day from B34
standing at it, her card's site (cast/people_day.py). The Drift's grade is in frame/grades.py. V3's tracks, SL51 and the
door's sacking are lines. n43 is the walking sheet's grey-haired woman in a pale robe, with day three's headless shaft
for her stick.

Story spoilers (content/team/week-eight/week-eight.md, Art): never shown to the owner."""
from __future__ import annotations

import math
import random
from collections.abc import Iterable

from PIL import Image

from day_eight import dayeight_made as made8
from day_one import dayone
from day_one.dayone_world import FOG, blank_mask, soft
from day_thirty_six.daythirtysix_poses import COLUMN
from day_three.daythree_poses import staff
from day_two.daytwo_poses import Who, person
from frame.output import Layer

TURNED = "feature:drift_three"
"""V1, the Drift's third turn: the Still's fog and lid end, and the column stands again, leaning."""
TORN = "feature:snares_torn"
"""V2: the wind has torn the snares out."""
SNARES = ("snare_1", "snare_2", "snare_3", "snare_4")
"""The runs as the scene draws them, in the order `snare_line` lays them again: the last is `snare_4`, the card's site."""
WALKING = "running:walk_the_line"
"""A53 at first light: n43 at the last snare before B34 lands at its finish."""
MARGARET: Who = ("timefantasy_characters/timefantasy_characters/sheets/chara3.png", 2)
"""A woman with long grey hair in a pale robe, worn by the grime to a dull grey."""
AT_SNARE = (652, 326)
"""Her feet by day: just behind the last snare and to its left, facing it, above the beds and clear of n3 and n12 beside
them."""
CROUCHED = (660, 326)
"""Her feet at the last snare while the line is walked, crouched over it."""
LEAN = 16
"""How far the column's top is blown east of its foot, at the art's half grain."""


def stick_in_hand() -> tuple[Image.Image, float, float]:
    """The shaft planted out in front of her, held at its top: a walking stick, clear of her robe so it reads."""
    shaft = staff()
    return shaft, 6, -shaft.height + 2


def standing() -> Image.Image:
    return person(MARGARET, "right", AT_SNARE, held=[stick_in_hand()])


def crouched() -> Image.Image:
    """Down at the snare, a frame cut short, the stick across her knees as day four's old man holds his."""
    shaft = staff()
    return person(MARGARET, "right", CROUCHED, drop=9, held=[(shaft, -shaft.width + 8, -shaft.height // 2 - 4)])


def bent_column() -> Image.Image:
    """Day thirty-six's column, its puffs pushed east more the higher they climb."""
    m, d = blank_mask()
    rng = random.Random(50)
    x0, base, top = COLUMN
    n = 26
    for k in range(n):
        t = k / (n - 1)
        y = base - t * (base - top) * 0.8
        x = x0 + LEAN * t * t + 0.8 * math.sin(t * 3.1) + rng.uniform(-0.4, 0.4)
        r = 1.3 + t * 2.4
        d.ellipse((x - r, y - r, x + r, y + r), fill=round(200 - 150 * t))
    return soft(m, 0.9, (36, 72, 116, 160), FOG)


def end_the_still(layers: Iterable[Layer]) -> list[Layer]:
    """`layers` with the Still's fog and lid ended at the turn, and the snares the scene drew hidden once torn."""
    ends = {"fog_still_3": TURNED, "horizon_lid": TURNED, **{s: TORN for s in SNARES}}
    out = list(layers)
    for layer in out:
        if layer["id"] in ends:
            layer["until"] = "|".join(t for t in (layer.get("until"), ends[layer["id"]]) if t)
    return out


def world_layers() -> list[Layer]:
    return [Layer(id="horizon_lean", img=bent_column(), when=TURNED)]


def snare_layers() -> list[Layer]:
    drawn = [dayone.snare(0), dayone.snare(1), dayone.snare(2), made8.snare_4()]
    return [Layer(id=f"{s}_relaid", img=img, when=f"pushes:snare_line@{k + 1}") for k, (s, img) in enumerate(zip(SNARES, drawn))]


def figure_layers() -> list[Layer]:
    return [Layer(id="figure_n43_at_the_last_snare", img=crouched(), when=WALKING)]
