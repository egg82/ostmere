"""While a crew's job has a person, the view's `job` on their day names it, as the player's own day names a tapped one (781)."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.cards import ByCrew, Crew, Member
from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import ALWAYS, Case
from ashfall_app.design.effects import CrewTarget, PersonTarget
from ashfall_app.design.ids import StretchId
from ashfall_app.design.records import Screen
from ashfall_app.economy.state import CardState, Segment
from ashfall_app.engine.core.ids import CardId
from ashfall_app.game.api import view
from ashfall_app.game.work import DayView
from tests.economy.small import card, line
from tests.game.shown.test_people_listed import ANN, BOB, HEARTH, begun, game, met, working

CARVE = CardId("carve")
WALLS = replace(card("walls"), doer=ByCrew(CrewTarget(HEARTH)), work_hh=(Case(ALWAYS, Fraction(80)),))
QUARRY = replace(line("ore", {"wood": 1}), doer=ByCrew(CrewTarget(HEARTH)))


def crewed(size: int | None, beside: bool = False) -> Catalogue:
    made = game(CARVE)
    members = (ANN,) if size == 1 else (ANN, BOB)
    crew = Crew(HEARTH, ALWAYS, None, tuple(Member(PersonTarget(who), ALWAYS) for who in members), size, (), StretchId("i-0"))
    word = Screen("ui-words", "crew:hearth", ALWAYS, {"kind": "crew", "text": "The hearth crew"})
    lines = {**made.lines, "card:walls": (replace(made.lines["card:carve"][0], id="name_walls", text="name_walls"),)}
    return replace(made, cards={**made.cards, WALLS.id: WALLS, **({QUARRY.id: QUARRY} if beside else {})}, lines={**lines, "card:ore": (replace(made.lines["card:carve"][0], id="name_ore", text="name_ore"),)}, crews=(crew,), screens=(*made.screens, word))


def day(size: int | None, state: CardState, beside: bool = False, word: bool = True) -> DayView:
    made = crewed(size, beside)
    if not word:
        made = replace(made, screens=tuple(s for s in made.screens if s.id != "crew:hearth"))
    save = met(working(begun(made), ANN, CARVE), ANN, BOB)
    save = replace(save, economy=replace(save.economy, cards={**save.economy.cards, WALLS.id: state}))
    [found] = [d for d in view(save, made).days if ANN in (d.who, d.person)]
    return found


@pytest.mark.parametrize("size", [1, None])
def test_their_day_names_the_crews_job_until_it_ends(size: int | None) -> None:
    under_way = day(size, CardState(work=Segment(0, 0, 0)))
    assert (under_way.job, under_way.on) == (WALLS.id, None) and under_way.running == ANN
    assert under_way.crew_has == (None if size else HEARTH) and under_way.mix_has == 0
    assert day(size, CardState(stage=1)).job is None


def test_a_job_with_a_part_of_their_day_is_a_line_of_it_and_not_what_has_them() -> None:
    under_way = day(None, CardState(work=Segment(0, 0, 0)), beside=True)
    assert (under_way.job, under_way.job_parts) == (None, ((WALLS.id, 5_000), (QUARRY.id, 5_000)))


@pytest.mark.parametrize("word", [True, False])
def test_the_crews_lines_leave_their_mix_unsaid_and_name_the_crew(word: bool) -> None:
    lines = day(None, CardState(stage=1), beside=True, word=word)
    assert (lines.job, lines.job_parts, lines.crew_has, lines.mix_has) == (None, ((QUARRY.id, 10_000),), HEARTH, 0)


def test_a_mix_that_has_their_whole_day_is_sent_no_number() -> None:
    assert day(1, CardState(stage=1)).mix_has is None
