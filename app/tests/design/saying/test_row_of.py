"""A closed row's line is written in the lines files, under `row:<offer>` (format.md, Lines)."""

import pytest

from ashfall_app.design.compile.checks import row_of
from ashfall_app.design.records import Line
from tests.game.shown.test_view_small import asked
from tests.story.small import catalogue, line, sets, state


@pytest.mark.parametrize(("bad", "about"), [
    (line("a", "row:o_gone"), "row:o_gone"), (line("a", "row:o_ash", who="ann"), "a"), (line("a", "row:o_ash", sets=sets(told=True)), "a")])
def test_one_that_no_closed_row_could_say_is_refused(bad: Line, about: str) -> None:
    made = catalogue(states=(state("told"),), lines=(bad,), questions=(asked("o_ash"),))
    assert [fault.split(": ")[0] for fault in row_of(made)] == [about]


def test_versions_of_a_row_pass() -> None:
    lines = (line("a", "row:o_ash", 1), line("b", "row:o_ash", 1))
    made = catalogue(lines=lines, questions=(asked("o_ash"),))
    assert not list(row_of(made))
