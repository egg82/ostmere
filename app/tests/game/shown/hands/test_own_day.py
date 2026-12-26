"""A crew of one named person is that person's row and day (SC72): the view says whose it is, saved or not, and the wire names it after them."""
from dataclasses import replace

import pytest

from ashfall_app.api.game import requests as r
from ashfall_app.api.game.asked import action
from ashfall_app.api.game.convert import wire_view
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.cards import Crew, Member
from ashfall_app.design.conditions import ALWAYS
from ashfall_app.design.effects import PersonTarget
from ashfall_app.design.ids import CrewId, PersonId, StretchId
from ashfall_app.design.records import Screen
from ashfall_app.economy.state import Day
from ashfall_app.game.api import view
from ashfall_app.game.save import Save
from tests.game.shown.test_people_listed import ANN, BOB, CUT, HEARTH, N1, begun, done, game, late, listed, met, working
from tests.story.conftest import made

__all__ = ["made"]


def sole(made: Catalogue) -> PersonId:
    [member] = next(c for c in made.crews if c.crew == N1).members
    assert isinstance(member.who, PersonTarget)
    return member.who.person


@pytest.mark.parametrize("saved", [True, False])
def test_past_the_beat_one_named_has_their_day_and_their_row(made: Catalogue, saved: bool):
    save, who = late(made, 2), sole(made)
    if not saved:
        save = replace(save, economy=replace(save.economy, days={k: v for k, v in save.economy.days.items() if k != N1}))
    got = view(save, made)
    [day] = [d for d in got.days if d.who == N1]
    [person] = [p for p in got.people if p.person == who]
    assert (day.person, person.crew) == (who, None)
    assert [d.who for d in got.days].count(who) == 0
    wired = wire_view(got)
    [sent] = [d for d in wired.days if d.owner == N1]
    assert (sent.person, sent.name) == (who, next(p.name for p in wired.people if p.person == who))
    if saved:
        assert person.card is not None and person.card in {c.card for c in got.cards}
        assert [p.card for p in wired.people if p.person == who] == [person.card]


def test_their_day_is_edited_saved_run_and_ruled_through_the_wire(made: Catalogue):
    save = late(made, 2)
    for sent in (r.SaveMix.model_validate({"kind": "save_mix", "mix": "hers", "parts": [{"kind": "card", "card": CUT, "share": 10_000}], "name": "hers"}),
                 r.RunMix.model_validate({"kind": "run_mix", "owner": N1, "mix": "hers"}),
                 r.SetRules.model_validate({"kind": "set_rules", "owner": N1, "rules": []})):
        save = done(save, made, action(sent, made))
    [day] = [d for d in view(save, made).days if d.who == N1]
    assert (day.person, day.active, day.running) == (sole(made), "hers", "hers")


def crew(size: int) -> Catalogue:
    made = game(CUT)
    record = Crew(HEARTH, ALWAYS, None, tuple(Member(PersonTarget(p), ALWAYS) for p in (ANN, BOB)[:size]), size, (), StretchId("i-0"))
    return replace(made, crews=(record,))


def worded(made: Catalogue) -> Catalogue:
    word = Screen("ui-words", "crew:hearth", ALWAYS, {"kind": "crew", "text": "The hearth crew"})
    return replace(made, screens=(*made.screens, word))


def saved_for(save: Save, who: CrewId) -> Save:
    save = working(save, ANN, CUT)
    return replace(save, economy=replace(save.economy, days={who: Day(save.economy.mixes[-1].id)}))


def test_a_second_member_turns_the_persons_day_into_the_crews():
    one, two = crew(1), crew(2)
    got, there = listed(saved_for(met(begun(one), ANN, BOB), HEARTH), one)
    [day] = [d for d in got.days if d.who == HEARTH]
    assert (day.person, there[ANN].crew, day.active) == (ANN, None, ANN)
    two = worded(two)
    got, there = listed(saved_for(met(begun(two), ANN, BOB), HEARTH), two)
    [day] = [d for d in got.days if d.who == HEARTH]
    assert (day.person, there[ANN].crew, there[BOB].crew, day.active) == (None, HEARTH, HEARTH, ANN)


def test_one_who_is_not_met_is_named_by_no_day():
    one = crew(1)
    got, _ = listed(begun(one), one)
    assert [d.person for d in got.days if d.person] == []
