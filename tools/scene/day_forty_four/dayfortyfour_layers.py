"""Day forty-four's layers (app/ashfall_app/rules/days/week_seven/day_forty_four.toml), in the groups build.py splices
into its draw order: the old man and the player at the forge's fire from B31 (`forge:lesson`, by day). The deep walks,
the tries and the jobs are off the scene or at the forge as it already stands (each card's `site`), so nothing else
here is new. Both figures are the kit's walking sheets: the player from behind and `n26`.

Story spoilers (content/team/week-seven/week-seven.md, Art): never shown to the owner."""
from __future__ import annotations

from cast import roles
from day_thirty_nine.daythirtynine_layers import SEATED
from day_thirty_nine.daythirtynine_poses import AT_THE_FORGE, FORGING_AT
from day_two.daytwo_poses import person
from cast.people_moments import ARRIVALS
from draw.figures import from_behind
from frame.output import Layer

LESSON = "feature:holding_told&day&store:hold_clock@0..4"
"""B31, at A50's finish, by day, until W8 four hours on (day_forty_five.toml `hold_clock`, hours since B31): a window in
`when`, not an `until`, so the poses that step aside for it come back with it."""
PLAYER_AT = FORGING_AT
"""The player's feet before the forge's left side, back to the camp and facing its fire: the smith's spot as it was
lit. The reapers' row is close below the anvil's front, and a step further left meets the cook above."""
N26_AT = AT_THE_FORGE["n30"][:2]
"""`n26`'s feet on the forge's other side, facing the player across its fire."""


def figure_layers() -> list[Layer]:
    return [
        Layer(id="figure_lesson_player", img=from_behind(PLAYER_AT), when=LESSON),
        Layer(id="figure_lesson_n26", img=person(ARRIVALS["n26"], "left", N26_AT), when=LESSON),
    ]


STEP_ASIDE: dict[str, tuple[str, ...]] = {
    **{layer_id: (LESSON,) for layer_id in ("figure_by_fire", *SEATED)},
    **{layer_id: (LESSON,) for layer_id in roles.poses_of("n26")},
}
"""The player leaves the fire and the stool, and `n26` the fire, while they stand at the forge."""
