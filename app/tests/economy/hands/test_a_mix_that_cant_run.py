"""A mix never starts a job that the player didn't put in it: with every job of it held by a flag, short or full, whoever it is on stands
idle and isn't sent to the town's other cards."""
from collections.abc import Mapping
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import ByCrew, Card
from ashfall_app.design.conditions import ALWAYS, Case, Fact
from ashfall_app.design.effects import CrewTarget, Do, On, Per, PersonTarget
from ashfall_app.design.ids import CrewId, PersonId, StateId
from ashfall_app.design.records import StateDef, StateKind
from ashfall_app.economy.hands.people import hands_now
from ashfall_app.economy.loop import Asks
from ashfall_app.economy.state import CardShare, Day, Mix
from ashfall_app.engine.core.ids import CardId, MixId
from tests.economy.hands.test_own_jobs import CREWS, OTHER, PUPIL, STONE
from tests.economy.skills.test_skills import ASKED
from tests.economy.small import OPEN, Played, line, rate, small
from tests.economy.towns import holding

SHUT = StateId("shut")
HELD = replace(line("carve", {"spoons": 1}), doer=ByCrew(PersonTarget(PUPIL)))
SHORT = replace(line("saw", {"spoons": 1}, {"log": 3}), doer=ByCrew(PersonTarget(PUPIL)))
FULL = replace(line("dig", {"roots": 1}), doer=ByCrew(PersonTarget(PUPIL)))
ANYONES = line("ore", {"spoons": 1})
"""Open to everybody, and in no mix."""


def hands(job: Card, on: PersonId | CrewId) -> Mapping[PersonId, Mapping[CardId, Fraction]]:
    """`job` is all of the mix that `on` has, and the crew's own where it is the crew's mix."""
    out = small(rate("cellar", On.CAP, "roots", 5, Per.STANDING, Do.ADD), cards=(job, ANYONES), stores=("spoons", "roots", "log"))
    made = replace(out, states={**out.states, SHUT: StateDef(SHUT, StateKind.FLAG, (), None, None, waits=(HELD.id,), waits_word="shut")},
                   people={p: (Case(ALWAYS, True),) for p in (PUPIL, OTHER)}, crews=CREWS if on == STONE else ())
    if on == STONE:
        made = replace(made, cards={**made.cards, job.id: replace(job, doer=ByCrew(CrewTarget(STONE)))})
    mine = Mix(MixId("mine"), "mine", (CardShare(job.id, 10_000),))
    economy = replace(holding(roots=5), mixes=(mine,), days={on: Day(mine.id)})
    loop = Played(economy, made, {**OPEN, (Fact.STATE, ASKED): PUPIL, (Fact.STATE, SHUT): True}, Asks(hands_now))
    loop.run(1)
    return loop.now().table.each


@pytest.mark.parametrize("job", [HELD, SHORT, FULL], ids=["held", "short", "full"])
@pytest.mark.parametrize(("on", "idle"), [(PUPIL, (PUPIL,)), (STONE, (PUPIL, OTHER))], ids=["person", "crew"])
def test_nobody_on_it_goes_over_to_another_job(job: Card, on: PersonId | CrewId, idle: tuple[PersonId, ...]) -> None:
    got = hands(job, on)

    assert all(ANYONES.id not in got.get(who, {}) for who in idle), got
