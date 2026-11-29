"""Day thirty-eight's layers (app/ashfall_app/rules/days/week_six/day_thirty_eight.toml), in the groups build.py splices
into its draw order: P7's trench and the glass laid in it a stage at a time, and the pair from the north standing at the
gate while O-steam waits for its answer. Every condition names an id from that chapter, so nothing here shows before X8.
Once answered the pair reap with the field's crew (`people_crews.REAPERS`); the stone things, the gallery and B28 are off
the scene (each card's `no_site`).

Story spoilers (content/team/week-six/week-six.md, Art): never shown to the owner."""
from __future__ import annotations

from cast.people_moments import ARRIVALS, WALKERS_AT
from day_thirty_eight import daythirtyeight_made as made
from day_two.daytwo_poses import person
from frame.output import Layer

PIPE = "forge_pipe"
DUG = f"project:trench|pushes:{PIPE}@1"
"""The trench is there once the player has dug it (`trench`, Lucy's job) or the pipe's first stage is laid in it."""
AT_THE_GATE = "feature:pipe_10h&store:meals@560"
"""O-steam's gate (`o_steam`): shown from here until it is answered, by the player or the kind's rule."""
ANSWERED = "answered:o_steam"
NORTH_PAIR = ("n27", "n28")


def made_layers() -> list[Layer]:
    return [
        Layer(id="pipe_trench", img=made.trench(), when=DUG),
        *[Layer(id=f"pipe_{n}", img=made.pipe(n), when=f"pushes:{PIPE}@{n}", until=f"pushes:{PIPE}@{n + 1}")
          for n in range(1, made.STAGES)],
        Layer(id=f"pipe_{made.STAGES}", img=made.pipe(made.STAGES), when=f"pushes:{PIPE}@{made.STAGES}"),
    ]


def figure_layers() -> list[Layer]:
    return [Layer(id=f"figure_{n}_at_the_gate", img=person(ARRIVALS[n], "down", at), when=AT_THE_GATE, until=ANSWERED)
            for n, at in zip(NORTH_PAIR, WALKERS_AT)]
