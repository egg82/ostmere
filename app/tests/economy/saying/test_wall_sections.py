"""The wall's sections still to lay (EN73), counted by hand from iii-8's `section_due`: of the seven that are wanted with nothing
known of the flats, four may be laid before `last_three` and three wait for it."""
import pytest
from tests.story import small as story

from ashfall_app.design.catalogue import Catalogue
from ashfall_app.design.conditions import Value
from ashfall_app.design.facts import KeptFacts
from ashfall_app.design.sum_language import Ref
from ashfall_app.game.api import new_save
from ashfall_app.game.blanks import numbers
from ashfall_app.game.joint import facts_of
from ashfall_app.game.known import Seam


@pytest.mark.parametrize(("states", "before_last", "left"), [
    ({}, 4, 4),
    ({"laid_here": 1}, 3, 3),
    ({"laid_here": 1, "last_three": True}, 3, 6),
    ({"posts_way": "follow"}, 5, 5),
    ({"laid_here": 4}, 0, 0),
    ({"laid_here": 7, "last_three": True}, 0, 0)])
def test_the_sections_left_are_those_section_due_lets_be_laid(made: Catalogue, states: dict[str, Value], before_last: int,
                                                              left: int) -> None:
    save = story.with_states(new_save(made, 7, 20 * 3600), **states)
    facts = facts_of(save, made, Seam())
    assert isinstance(facts, KeptFacts)
    ask = numbers(save, made, Seam())(facts)
    assert [ask(Ref("game", (n,), f"game:{n}")) for n in ("section_left_before_last", "section_left")] == [before_last, left]
