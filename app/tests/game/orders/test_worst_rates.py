"""EN44 on the real sheets: what `worst_way` takes from the town, and from when."""
from dataclasses import replace
from fractions import Fraction

import pytest

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Value
from ashfall_app.design.ids import PLAYER, BeatId, EffectId, PersonId, StateId, StretchId
from ashfall_app.economy.cards import send
from ashfall_app.economy.hands.people import in_town
from ashfall_app.economy.steps import day_bar, town
from ashfall_app.engine.core.ids import CardId, OfferId
from ashfall_app.game.api import Advanced, advance, new_save, view
from ashfall_app.game.calendar import since
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam
from ashfall_app.game.save import Save, encode
from tests.economy.small import DAY, HOUR
from tests.game.past_opening import past_opening
from tests.story.conftest import made

__all__ = ["made"]
LESSON, WAY, FIRST_ANSWER = CardId("worst_lesson"), StateId("worst_way"), StateId("o_worst")
NAMED, DARK = EffectId("after-the-ending/r_worst_named"), EffectId("after-the-ending/r_worst_dark")


def after_it(made: Catalogue, **states: Value) -> Save:
    save = past_opening(new_save(made, 7, 20 * HOUR), made)
    put = {StateId("final_way"): "sorrel", **{StateId(s): v for s, v in states.items()}}
    return replace(save, story=replace(save.story, states={**save.story.states, **put}, opened=save.story.opened | {StretchId("after-the-ending")}))


def taken(save: Save, made: Catalogue) -> tuple[dict[EffectId, Fraction], bool]:
    """Days a week that each of the two takes of all the town, and whether it takes any of the player's."""
    facts, all_, mine = facts_of(save, made, Seam()), dict[EffectId, Fraction](), False
    folk: tuple[PersonId, ...] = in_town(town(save.economy, made, facts))
    assert len(folk) > 1
    for who in folk:
        bar = day_bar(save.economy, made, facts, who)
        for claim in bar.claims if bar else ():
            if claim.source in (NAMED, DARK):
                all_[claim.source] = all_.get(claim.source, Fraction(0)) + claim.gets * 7
                mine = mine or who == PLAYER
    return all_, mine


@pytest.mark.parametrize(("way", "takes"), [("never", {NAMED: 2}), ("dark", {DARK: 1}), ("any", {}), (None, {})])
def test_each_way_takes_its_days_a_week_of_the_town_and_none_of_the_players(made: Catalogue, way: str | None, takes: dict[EffectId, int]) -> None:
    assert taken(after_it(made, worst_way=way) if way else after_it(made), made) == (takes, False)
    assert taken(after_it(made, worst_way=way, final_way="roll"), made) == ({}, False)


def test_once_answered_it_is_among_the_answers_that_can_be_changed_on_towns_page(made: Catalogue) -> None:
    save = after_it(made, o_worst="never", worst_way="never")
    save = replace(save, story=replace(save.story, seen={**save.story.seen, BeatId("worst_board"): since(save.calendar)}))
    row = next(q for q in view(save, made).questions if q.question == "o_worst")
    assert (row.change, row.place, row.about) == (True, "town", None) and [a.answer for a in row.answers if a.stands] == ["never"]


def test_left_and_teach_leave_the_way_as_it_was(made: Catalogue) -> None:
    asked = made.questions[OfferId("o_worst")]
    sets = {a.id: a.sets for a in asked.answers}
    assert asked.left and WAY not in asked.left.sets and FIRST_ANSWER in asked.left.sets
    assert {str(a) for a, put in sets.items() if WAY not in put} == {"teach"}


@pytest.fixture(scope="module")
def taught(made: Catalogue) -> tuple[Save, Advanced]:
    """The lesson picked and started (SC81), and two days on with nobody there."""
    save = after_it(made, o_worst="teach")
    save = replace(save, economy=send(save.economy, LESSON, ()))
    return save, advance(save, made, 2 * DAY)


def test_the_lesson_sets_it_as_it_is_done_with_nobody_there_and_the_days_go_from_then(made: Catalogue, taught: tuple[Save, Advanced]) -> None:
    save, whole = taught
    done = next(f.at for f in whole.finished if f.card == LESSON)
    assert HOUR < done < 2 * DAY - HOUR and whole.save.calendar.visits == save.calendar.visits
    before = advance(save, made, done - 1).save
    at = advance(before, made, done).save
    assert before.story.states.get(WAY) != "never" and taken(before, made) == ({}, False)
    assert at.story.states[WAY] == "never" and taken(at, made) == ({NAMED: 2}, False)


def test_the_two_days_of_the_lesson_are_the_same_in_many_looks(made: Catalogue, taught: tuple[Save, Advanced]) -> None:
    many, whole = taught
    for to in range(HOUR * 5 // 2, 2 * DAY + 1, HOUR * 5 // 2):
        many = advance(many, made, to).save
    assert encode(advance(many, made, 2 * DAY).save) == encode(whole.save)
