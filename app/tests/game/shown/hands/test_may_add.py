"""What "Add job" may offer on a row of the mix editor (SC46): a crew's row names its own jobs, anybody else's names the crews'
jobs that are theirs to take, and a card says whether it is a crew's at all."""
from dataclasses import replace

import pytest

from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.cards import ByCrew, Crew, Member
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.effects import CrewTarget, PersonTarget
from ashfall_app.design.ids import PLAYER, CrewId, PersonId, StretchId
from ashfall_app.design.records import Screen
from ashfall_app.economy.state import Day
from ashfall_app.game.api import view
from tests.game.shown.test_people_listed import ANN, DIG, HEARTH, SAW, WALK, game, met
from tests.game.shown.test_view_small import begun

YARD = CrewId("yard")


@pytest.mark.parametrize(("in_yard", "own"), [(ANN, []), (PLAYER, [WALK])])
def test_a_crews_day_has_its_own_jobs_and_a_persons_has_the_crews_jobs_that_are_theirs(in_yard: PersonId, own: list[str]):
    made = game(DIG, SAW, WALK)
    cards = {**made.cards, SAW: replace(made.cards[SAW], doer=ByCrew(CrewTarget(HEARTH), None)),
             WALK: replace(made.cards[WALK], doer=ByCrew(CrewTarget(YARD), None))}
    crews = tuple(Crew(crew, ALWAYS, None, (Member(PersonTarget(who), ALWAYS),), None, (), StretchId("i-0"))
                  for crew, who in ((HEARTH, ANN), (YARD, in_yard)))
    word = Screen("ui-words", "crew:hearth", ALWAYS, {"kind": "crew", "text": "The hearth crew"})
    made = replace(made, cards=cards, crews=crews, screens=(*made.screens, word))
    save = met(begun(made), ANN)
    save = replace(save, economy=replace(save.economy, days={**save.economy.days, ANN: Day(None), HEARTH: Day(None)}))
    got = wire_view(view(save, made))
    assert {d.owner: d.may_add for d in got.days} == {PLAYER: own, ANN: own, HEARTH: [SAW]}
    assert {c.card for c in got.cards if c.crews_job} & {DIG, SAW, WALK} == {SAW, WALK}
