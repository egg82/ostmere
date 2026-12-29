"""Which lines may play after a card's scene, and that every version of one does (EN22, format.md `after_scene`)."""
from dataclasses import replace

import pytest

from ashfall_app.design.compile.checks import after_scenes
from ashfall_app.design.records import Slot
from tests.story.small import card, catalogue, line, outcome, sets, state


@pytest.mark.parametrize("where", ["job@1", "job=won"])
def test_a_line_of_a_stage_or_an_outcome_may_play_after_its_scene(where: str) -> None:
    job = replace(card("job"), outcomes=(outcome("won"),))
    lines = (line("a", where), replace(line("b", where, 2), after_scene=True), replace(line("c", where, 2), after_scene=True))
    assert not list(after_scenes(catalogue(cards=(job,), lines=lines)))


def test_versions_of_one_line_that_differ_are_refused() -> None:
    lines = (replace(line("a", "job@1"), after_scene=True), line("b", "job@1"))
    assert [fault.split(":")[0] for fault in after_scenes(catalogue(cards=(card("job"),), lines=lines))] == ["job@1"]


@pytest.mark.parametrize("where", [Slot.GOAL, "card:job", "b1", "other@1"])
def test_a_line_of_anything_else_is_refused(where: Slot | str) -> None:
    lines = (replace(line("a", where), after_scene=True),)
    assert [fault.split(":")[0] for fault in after_scenes(catalogue(cards=(card("job"),), lines=lines))] == ["a"]


def test_a_line_that_plays_after_its_scene_sets_nothing() -> None:
    """What it set would hold before anybody had read it."""
    lines = (replace(line("a", "job@1", sets=sets(told=True)), after_scene=True), line("b", "job@1", 2, sets=sets(told=True)))
    made = catalogue(cards=(card("job"),), states=(state("told"),), lines=lines)
    assert [fault.split(":")[0] for fault in after_scenes(made)] == ["a"]
