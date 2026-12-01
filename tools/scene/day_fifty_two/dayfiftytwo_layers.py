"""Day fifty-two's layers (app/ashfall_app/rules/days/week_eight/day_fifty_two.toml), in the groups build.py splices into
its draw order: the dig by the ruin's stone a state at a time on `dig_hall`'s stages, stepped at B36 (`layers_seen`), and
its ladder once `dig_ladder` is done; n43 at the dig with her stick from V9 (`hall_marked`) until V11's hour on
`camp_clock` (`ruin:stick`), standing aside from the snare she minds by day; two of the Warm at the gate from O-split's
hour until it is answered (`gate:warm`). The causeway's start is day fifty-three's; the camp's chip, the trade, the
scribe's cards and SL53 are at the camp or the hall as they stand (each card's `site`). The pair who join stay off the
scene (the answers' `whereabouts`). The Warm are the monsters kit's hooded man in tan and the characters kit's in white.

Story spoilers (content/team/week-eight/week-eight.md, Art): never shown to the owner."""
from __future__ import annotations

from day_fifty.dayfifty_layers import MARGARET, stick_in_hand
from day_fifty_two import dayfiftytwo_dig as made
from day_two.daytwo_poses import Who, person
from frame.output import Layer

DIG = "dig_hall"
FLOORS = ((1, 1), (2, 2), (3, 5))
"""Each of the dig's states before the steps and the stage that shows it: the scrape, boards in the wall at V10's
stage, the second floor at V12's."""
STEPPED = "feature:layers_seen"
"""B36: the dig cut back into steps, floor under floor."""
AT_THE_RUIN = "feature:hall_marked&store:camp_clock@10..20"
"""V9 (`camp_clock` 10, hours since B35) until V11's hour: n43 where she paced it out."""
AT_THE_GATE = "feature:split_back&store:camp_clock@14"
"""O-split's gate (`o_split`): shown from here until it is answered, by the player or the kind's rule."""
ANSWERED = "answered:o_split"
MONSTERS = "tf_monsters_assetpack/tf_monsters_assetpack/TimeFantasy_Monsters/1x/"
SHEETS = "timefantasy_characters/timefantasy_characters/sheets/"
WARM: tuple[Who, Who] = ((MONSTERS + "npc5.png", 7), (SHEETS + "chara5.png", 5))
"""Two in hoods, one tan and one white, that no other figure wears."""
PAIR_AT = ((350, 160), (386, 161))
"""Inside the gate where day thirty-eight's pair stood, clear of its lamps."""
HER_FEET = (96, 228)
"""Right of the dig and its spoil, in front of the larder, facing it."""
STEP_ASIDE: dict[str, tuple[str, ...]] = {"figure_n43_at_work": (AT_THE_RUIN,)}
"""n43 leaves the snare she minds by day while she stands at the dig."""


def made_layers() -> list[Layer]:
    stages = [Layer(id=f"dig_{k}", img=made.dig(k), when=f"pushes:{DIG}@{at}", until=f"pushes:{DIG}@{FLOORS[k][1]}")
              for k, at in FLOORS[:-1]]
    return [*stages,
            Layer(id="dig_3", img=made.dig(3), when=f"pushes:{DIG}@{FLOORS[-1][1]}", until=STEPPED),
            Layer(id="dig_stepped", img=made.dig(4), when=STEPPED),
            Layer(id="dig_ladder", img=made.ladder(), when="project:dig_ladder")]


def figure_layers() -> list[Layer]:
    return [Layer(id="figure_n43_at_the_ruin", img=person(MARGARET, "left", HER_FEET, held=[stick_in_hand()]),
                  when=AT_THE_RUIN, until="dark"),
            *[Layer(id=f"figure_o_split_at_the_gate_{k + 1}", img=person(who, "down", at), when=AT_THE_GATE, until=ANSWERED)
              for k, (who, at) in enumerate(zip(WARM, PAIR_AT))]]
